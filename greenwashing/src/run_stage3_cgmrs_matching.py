#!/usr/bin/env python3
"""Stage 3 Counterexample-Guided Modular RegExp Synthesis (CG-MRS) Matching Engine.

Executes a synthesized Stage 3 CG-MRS rulebook against SEC Form 10-K filings to
produce Label Studio-compatible prediction JSON files ready for downstream
evaluation by ``src/evaluate_pipeline_rounds.py``.

Architecture:
    1. Input resolution: loads Label Studio tasks from ``--import-json`` (with
       automatic fallback to ``seed_set/greenwashing-humanannotated-integrated.json``
       or raw ``*.txt`` filings in ``--corpus-dir``) and compiles CG-MRS rules.
    2. Offset-preserving normalization & hierarchical segmentation: normalizes
       CRLF/CR newlines to LF while maintaining an exact index map back to the
       original document characters, then segments each filing into paragraphs
       and abbreviation-aware sentences with exact character boundaries.
    3. Modular matching & negative-pattern veto engine: evaluates primary regex
       rules at sentence or paragraph granularity and applies rule-specific
       negative-pattern vetoes to eliminate false positives.
    4. Category-scoped coalescing & deduplication: merges overlapping or closely
       adjacent same-category spans (within ``--max-gap`` characters) while
       preserving triggering ``rule_ids`` in span metadata.
    5. Parallel execution & telemetry: distributes filings across worker
       processes and emits a structured category-level diagnostic summary.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
import json
import logging
from pathlib import Path
import re
import sys
import time
from typing import Any, Iterable, Optional, Sequence
import uuid


# ---------------------------------------------------------------------------
# Constants & Defaults
# ---------------------------------------------------------------------------

MODEL_VERSION = "stage3_cgmrs_v1"

DEFAULT_RULEBOOK = "rulebooks/stage3_cgmrs_rulebook_draft.json"
DEFAULT_CORPUS_DIR = "seed_set"
DEFAULT_IMPORT_JSON = "seed_set/label_studio_import.json"
FALLBACK_IMPORT_JSON = "seed_set/greenwashing-humanannotated-integrated.json"
DEFAULT_OUTPUT_JSON = "seed_set/stage3_cgmrs_seed_predictions.json"
DEFAULT_WORKERS = 8
DEFAULT_MAX_GAP = 15

CANONICAL_CATEGORIES: tuple[str, ...] = (
    "Decarbonization",
    "Transition Risk",
    "Physical Risk",
    "Green Financing",
    "Governance",
    "Regulatory Risk",
)

# Common English, legal, financial, and SEC filing abbreviations (lowercased, without trailing period)
ABBREVIATIONS: frozenset[str] = frozenset(
    {
        # Corporate & legal suffixes
        "inc",
        "corp",
        "co",
        "ltd",
        "llc",
        "llp",
        "lp",
        "plc",
        "pty",
        "pte",
        "bros",
        "assn",
        "assoc",
        "mfg",
        "mgmt",
        "intl",
        "natl",
        "gmbh",
        "srl",
        # Months
        "jan",
        "feb",
        "mar",
        "apr",
        "jun",
        "jul",
        "aug",
        "sep",
        "sept",
        "oct",
        "nov",
        "dec",
        # Titles & honorifics
        "mr",
        "mrs",
        "ms",
        "dr",
        "prof",
        "sr",
        "jr",
        "rev",
        "hon",
        "gov",
        "sen",
        "rep",
        "gen",
        "col",
        "pres",
        # Reference, measurement, & SEC filing terms
        "no",
        "nos",
        "vs",
        "v",
        "approx",
        "est",
        "etc",
        "al",
        "fig",
        "figs",
        "ref",
        "refs",
        "vol",
        "vols",
        "art",
        "sec",
        "secs",
        "subsec",
        "par",
        "para",
        "paras",
        "ch",
        "pp",
        "pg",
        "ex",
        "exh",
        "sched",
        "stmt",
        "reg",
        "regs",
        "pub",
        "dept",
        "div",
        "dist",
        "st",
        "ave",
        "blvd",
        "rd",
        "ste",
        "mt",
        "ft",
        "sq",
        "min",
        "max",
        "avg",
        "tel",
        "ext",
        "ed",
        "eds",
        "ann",
        "supp",
        "amend",
        "cf",
        "ibid",
        "op",
        "cit",
    }
)

# High-confidence sentence-initial words used to resolve ambiguous boundaries
# immediately following abbreviations/acronyms such as "U.S." or "Inc."
SENTENCE_STARTERS: frozenset[str] = frozenset(
    {
        "The",
        "We",
        "Our",
        "In",
        "As",
        "At",
        "On",
        "By",
        "For",
        "To",
        "Under",
        "During",
        "Through",
        "Throughout",
        "Pursuant",
        "Accordingly",
        "Additionally",
        "Although",
        "Because",
        "Certain",
        "Climate",
        "Consequently",
        "Furthermore",
        "Given",
        "However",
        "If",
        "It",
        "Management",
        "Moreover",
        "Nevertheless",
        "Overall",
        "Since",
        "Such",
        "There",
        "Therefore",
        "These",
        "They",
        "This",
        "Thus",
        "While",
        "With",
        "Within",
    }
)

# Precompiled regexes for document segmentation
_PARAGRAPH_SPLIT_RE = re.compile(r"\n[ \t]*\n+")
_SENT_CANDIDATE_RE = re.compile(r"([.!?]+)(?:[\"'\)\]\u201d\u2019]+)?(?=\s+|$)")
_DOTTED_ACRONYM_RE = re.compile(r"(?:^|[\s(\[\"'\u201c])(?:[A-Za-z]\.){2,}$")
_SECTION_HEADER_RE = re.compile(
    r"(?:^|\s)(?:Item|Part|Note|Section|Article|Exhibit|Schedule|Table|Figure)\s+[0-9A-Za-z]{1,4}\.$",
    re.IGNORECASE,
)
_LEADING_LIST_NUM_RE = re.compile(r"^(?:\(?\d{1,3}|[A-Za-z])\.$")
_WORD_BEFORE_DOT_RE = re.compile(r"([A-Za-z]+)\.$")
_SINGLE_UPPER_INITIAL_RE = re.compile(r"(?:^|[\s(\[\"'\u201c])[A-Z]\.$")
_NEXT_TOKEN_RE = re.compile(r"[\"'\(\[\u201c\u2018]*([A-Za-z0-9]+)")

LOGGER = logging.getLogger("stage3_cgmrs_matching")


# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RuleSpec:
    """Serializable representation of a CG-MRS rule."""

    rule_id: str
    category: str
    pattern: str
    negative_patterns: tuple[str, ...]
    expansion_mode: str


@dataclass(frozen=True)
class CompiledRule:
    """Precompiled CG-MRS rule ready for high-throughput matching."""

    rule_id: str
    category: str
    pattern: re.Pattern[str]
    negative_patterns: tuple[re.Pattern[str], ...]
    expansion_mode: str


@dataclass(frozen=True)
class TextSpan:
    """Character-indexed text unit (paragraph or sentence) in normalized text."""

    start: int
    end: int
    text: str


@dataclass(frozen=True)
class CandidateSpan:
    """Unmerged span candidate emitted by a non-vetoed rule match."""

    start: int
    end: int
    category: str
    rule_id: str


@dataclass
class CoalescedSpan:
    """Merged same-category span retaining all triggering rule IDs."""

    start: int
    end: int
    category: str
    rule_ids: set[str] = field(default_factory=set)


@dataclass
class CategoryMetrics:
    """Per-category diagnostic counters."""

    triggered: int = 0
    vetoed: int = 0
    retained: int = 0

    def merge(self, other: CategoryMetrics) -> None:
        self.triggered += other.triggered
        self.vetoed += other.vetoed
        self.retained += other.retained


# ---------------------------------------------------------------------------
# Rulebook Loading & Compilation
# ---------------------------------------------------------------------------


def _extract_raw_rule_entries(payload: Any) -> list[dict[str, Any]]:
    """Extract a flat list of rule dicts from common rulebook JSON layouts."""
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]

    if isinstance(payload, dict):
        if isinstance(payload.get("rules"), list):
            return [item for item in payload["rules"] if isinstance(item, dict)]

        if isinstance(payload.get("rulebook"), dict):
            extracted: list[dict[str, Any]] = []
            for cat_name, cat_rules in payload["rulebook"].items():
                if isinstance(cat_rules, list):
                    for item in cat_rules:
                        if isinstance(item, dict):
                            entry = dict(item)
                            entry.setdefault("category", cat_name)
                            extracted.append(entry)
            if extracted:
                return extracted

        if isinstance(payload.get("rulebook"), list):
            return [item for item in payload["rulebook"] if isinstance(item, dict)]

        if isinstance(payload.get("categories"), dict):
            extracted: list[dict[str, Any]] = []
            for cat_name, cat_rules in payload["categories"].items():
                if isinstance(cat_rules, list):
                    for item in cat_rules:
                        if isinstance(item, dict):
                            entry = dict(item)
                            entry.setdefault("category", cat_name)
                            extracted.append(entry)
            if extracted:
                return extracted

        # Category-keyed top-level dict: {"Decarbonization": [{...}, ...], ...}
        extracted = []
        for key, value in payload.items():
            if isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
                for item in value:
                    entry = dict(item)
                    entry.setdefault("category", key)
                    extracted.append(entry)
        if extracted:
            return extracted

    raise ValueError(
        "Unrecognized rulebook JSON format. Expected a list of rule objects, "
        "a dict with a 'rules' list, or a category-keyed mapping of rule lists."
    )


def load_rulebook(rulebook_path: Path) -> list[RuleSpec]:
    """Load and validate CG-MRS rule specifications from JSON."""
    if not rulebook_path.is_file():
        raise FileNotFoundError(f"Rulebook file not found: {rulebook_path}")

    with rulebook_path.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)

    raw_entries = _extract_raw_rule_entries(payload)
    if not raw_entries:
        raise ValueError(f"Rulebook contains zero rules: {rulebook_path}")

    specs: list[RuleSpec] = []
    seen_ids: set[str] = set()

    for idx, entry in enumerate(raw_entries):
        rule_id = str(entry.get("rule_id", "")).strip()
        category = str(entry.get("category", "")).strip()
        pattern = entry.get("pattern")
        raw_negatives = entry.get("negative_patterns") or []
        expansion_mode = str(entry.get("expansion_mode", "sentence")).strip().lower()

        if not rule_id:
            raise ValueError(f"Rule at index {idx} is missing a valid 'rule_id'.")
        if rule_id in seen_ids:
            LOGGER.warning("Duplicate rule_id detected in rulebook: %s", rule_id)
        seen_ids.add(rule_id)

        if not category:
            raise ValueError(f"Rule '{rule_id}' is missing a valid 'category'.")
        if not isinstance(pattern, str) or not pattern:
            raise ValueError(f"Rule '{rule_id}' is missing a non-empty string 'pattern'.")
        if not isinstance(raw_negatives, list) or not all(
            isinstance(p, str) for p in raw_negatives
        ):
            raise ValueError(
                f"Rule '{rule_id}' has invalid 'negative_patterns' (expected list[str])."
            )
        if expansion_mode not in {"sentence", "paragraph"}:
            raise ValueError(
                f"Rule '{rule_id}' has invalid expansion_mode='{expansion_mode}'. "
                "Expected 'sentence' or 'paragraph'."
            )

        neg_tuple = tuple(p for p in raw_negatives if p)
        specs.append(
            RuleSpec(
                rule_id=rule_id,
                category=category,
                pattern=pattern,
                negative_patterns=neg_tuple,
                expansion_mode=expansion_mode,
            )
        )

    return specs


def compile_rules(
    specs: Sequence[RuleSpec],
) -> tuple[list[CompiledRule], list[CompiledRule]]:
    """Compile all rule patterns and negative patterns with ``re.IGNORECASE``.

    Returns:
        A tuple ``(sentence_rules, paragraph_rules)``.
    """
    sentence_rules: list[CompiledRule] = []
    paragraph_rules: list[CompiledRule] = []

    for spec in specs:
        try:
            primary_re = re.compile(spec.pattern, re.IGNORECASE)
        except re.error as exc:
            raise ValueError(
                f"Failed to compile primary regex for rule '{spec.rule_id}': {exc}"
            ) from exc

        compiled_negatives: list[re.Pattern[str]] = []
        for neg_idx, neg_pat in enumerate(spec.negative_patterns):
            try:
                compiled_negatives.append(re.compile(neg_pat, re.IGNORECASE))
            except re.error as exc:
                raise ValueError(
                    f"Failed to compile negative_patterns[{neg_idx}] for rule "
                    f"'{spec.rule_id}': {exc}"
                ) from exc

        compiled = CompiledRule(
            rule_id=spec.rule_id,
            category=spec.category,
            pattern=primary_re,
            negative_patterns=tuple(compiled_negatives),
            expansion_mode=spec.expansion_mode,
        )
        if compiled.expansion_mode == "sentence":
            sentence_rules.append(compiled)
        else:
            paragraph_rules.append(compiled)

    return sentence_rules, paragraph_rules


# ---------------------------------------------------------------------------
# Offset-Preserving Normalization & Hierarchical Segmentation
# ---------------------------------------------------------------------------


def normalize_text_with_offset_map(raw_text: str) -> tuple[str, Optional[list[int]]]:
    """Normalize CRLF/CR line endings to LF while preserving exact raw offsets.

    If ``raw_text`` contains no carriage returns, returns ``(raw_text, None)``
    with zero copy or mapping overhead. Otherwise, returns ``(norm_text, offset_map)``
    where ``offset_map[i]`` gives the exact character index in ``raw_text`` for
    character ``i`` in ``norm_text``, plus a trailing sentinel ``len(raw_text)``.
    """
    if "\r" not in raw_text:
        return raw_text, None

    norm_chars: list[str] = []
    offset_map: list[int] = []
    idx = 0
    length = len(raw_text)

    while idx < length:
        ch = raw_text[idx]
        if ch == "\r":
            norm_chars.append("\n")
            offset_map.append(idx)
            if idx + 1 < length and raw_text[idx + 1] == "\n":
                idx += 2
            else:
                idx += 1
        else:
            norm_chars.append(ch)
            offset_map.append(idx)
            idx += 1

    offset_map.append(length)
    return "".join(norm_chars), offset_map


def map_span_to_raw(
    start: int, end: int, offset_map: Optional[list[int]]
) -> tuple[int, int]:
    """Map normalized character offsets ``[start, end)`` back to raw text."""
    if offset_map is None:
        return start, end
    return offset_map[start], offset_map[end]


def _trim_span(text: str, start: int, end: int) -> Optional[TextSpan]:
    """Trim leading/trailing whitespace from ``text[start:end]`` adjusting offsets."""
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    if start >= end:
        return None
    return TextSpan(start=start, end=end, text=text[start:end])


def segment_paragraphs(norm_text: str) -> list[TextSpan]:
    """Segment normalized filing text into paragraphs on double newlines.

    Records exact document-level ``[start, end)`` offsets for every non-empty
    paragraph.
    """
    paragraphs: list[TextSpan] = []
    cursor = 0

    for sep_match in _PARAGRAPH_SPLIT_RE.finditer(norm_text):
        para = _trim_span(norm_text, cursor, sep_match.start())
        if para is not None:
            paragraphs.append(para)
        cursor = sep_match.end()

    tail = _trim_span(norm_text, cursor, len(norm_text))
    if tail is not None:
        paragraphs.append(tail)

    return paragraphs


def _is_sentence_boundary(
    para_text: str,
    sent_local_start: int,
    punct: str,
    punct_end: int,
    match_end: int,
) -> bool:
    """Determine whether a candidate punctuation match closes a sentence."""
    para_len = len(para_text)

    # End of paragraph always closes the current sentence
    rest_start = match_end
    while rest_start < para_len and para_text[rest_start].isspace():
        rest_start += 1
    if rest_start >= para_len:
        return True

    # Look ahead at the first token following the punctuation + whitespace
    next_char = para_text[rest_start]
    next_token_match = _NEXT_TOKEN_RE.match(para_text, rest_start)
    next_token = next_token_match.group(1) if next_token_match else ""

    # Question marks and exclamation points terminate sentences unless followed
    # by a lowercase continuation word
    if punct[0] in ("!", "?"):
        if next_char.islower():
            return False
        return True

    # Multi-dot ellipsis ("..." or ".."): split only if followed by a clear
    # uppercase sentence start
    if len(punct) > 1:
        return bool(next_token and next_token[0].isupper())

    # Single period logic:
    # 1. Never split if the next non-space token starts with a lowercase letter
    if next_char.islower() or (next_token and next_token[0].islower()):
        return False

    prefix = para_text[sent_local_start:punct_end]

    # 2. Avoid splitting leading numbered/lettered list markers ("1. ", "a. ")
    if _LEADING_LIST_NUM_RE.match(prefix.strip()):
        return False

    # 3. Avoid splitting SEC structural references ("Item 1A. Risk Factors")
    if _SECTION_HEADER_RE.search(prefix):
        return False

    # 4. Dotted acronyms ("U.S.", "U.K.", "E.U.", "L.L.C.", "e.g.", "i.e.")
    #    Split only when followed by a high-confidence sentence-initial word
    #    (e.g., "...in the U.S. We expect...")
    if _DOTTED_ACRONYM_RE.search(prefix):
        return next_token in SENTENCE_STARTERS

    # 5. Single uppercase middle initial or outline letter ("John A. Smith")
    if _SINGLE_UPPER_INITIAL_RE.search(prefix):
        return next_token in SENTENCE_STARTERS

    # 6. Known abbreviations ("Inc.", "Co.", "No.", "vs.", "Jan.", "approx.")
    word_match = _WORD_BEFORE_DOT_RE.search(prefix)
    if word_match:
        prev_word = word_match.group(1)
        prev_lower = prev_word.lower()
        if prev_lower in ABBREVIATIONS:
            # Never split before a digit ("No. 5", "Jan. 15", "approx. 10%")
            # or opening parenthesis ('Inc. ("Company")')
            if next_char.isdigit() or next_char in ("(", "[", '"', "'", "\u201c"):
                return False
            # Allow boundary if abbreviation closes a clause followed by a
            # canonical sentence starter (e.g., "...Corp. Our board...")
            if prev_lower in {"inc", "corp", "co", "ltd", "llc", "llp", "lp", "plc", "etc"}:
                return next_token in SENTENCE_STARTERS
            return False

    return True


def segment_sentences(para: TextSpan) -> list[TextSpan]:
    """Segment a paragraph into sentences with exact document-level offsets."""
    para_text = para.text
    para_offset = para.start
    sentences: list[TextSpan] = []

    local_start = 0
    for match in _SENT_CANDIDATE_RE.finditer(para_text):
        punct = match.group(1)
        punct_end = match.end(1)
        match_end = match.end()

        if _is_sentence_boundary(para_text, local_start, punct, punct_end, match_end):
            trimmed = _trim_span(para_text, local_start, match_end)
            if trimmed is not None:
                sentences.append(
                    TextSpan(
                        start=para_offset + trimmed.start,
                        end=para_offset + trimmed.end,
                        text=trimmed.text,
                    )
                )
            local_start = match_end

    if local_start < len(para_text):
        trimmed = _trim_span(para_text, local_start, len(para_text))
        if trimmed is not None:
            sentences.append(
                TextSpan(
                    start=para_offset + trimmed.start,
                    end=para_offset + trimmed.end,
                    text=trimmed.text,
                )
            )

    return sentences


def segment_document(norm_text: str) -> tuple[list[TextSpan], list[TextSpan]]:
    """Segment a normalized filing into ``(paragraphs, sentences)``."""
    paragraphs = segment_paragraphs(norm_text)
    sentences: list[TextSpan] = []
    for para in paragraphs:
        sentences.extend(segment_sentences(para))
    return paragraphs, sentences


# ---------------------------------------------------------------------------
# Matching, Vetoing, Coalescing, & Prediction Formatting
# ---------------------------------------------------------------------------


def coalesce_category_spans(
    candidates: Sequence[CandidateSpan], max_gap: int
) -> list[CoalescedSpan]:
    """Sort and coalesce overlapping or adjacent spans within one category.

    Spans are merged whenever ``next_span.start - current.end <= max_gap``.
    """
    if not candidates:
        return []

    ordered = sorted(candidates, key=lambda span: (span.start, span.end))
    merged: list[CoalescedSpan] = []

    current = CoalescedSpan(
        start=ordered[0].start,
        end=ordered[0].end,
        category=ordered[0].category,
        rule_ids={ordered[0].rule_id},
    )

    for cand in ordered[1:]:
        if cand.start - current.end <= max_gap:
            if cand.end > current.end:
                current.end = cand.end
            current.rule_ids.add(cand.rule_id)
        else:
            merged.append(current)
            current = CoalescedSpan(
                start=cand.start,
                end=cand.end,
                category=cand.category,
                rule_ids={cand.rule_id},
            )

    merged.append(current)
    return merged


def match_filing_text(
    raw_text: str,
    sentence_rules: Sequence[CompiledRule],
    paragraph_rules: Sequence[CompiledRule],
    max_gap: int,
) -> tuple[list[dict[str, Any]], dict[str, CategoryMetrics]]:
    """Execute Stage 3 CG-MRS matching and vetoing on a single 10-K filing."""
    metrics: dict[str, CategoryMetrics] = defaultdict(CategoryMetrics)

    if not raw_text or not raw_text.strip():
        return [], metrics

    norm_text, offset_map = normalize_text_with_offset_map(raw_text)
    paragraphs, sentences = segment_document(norm_text)

    candidates_by_category: dict[str, list[CandidateSpan]] = defaultdict(list)

    # Sentence-level rules
    for rule in sentence_rules:
        cat_metrics = metrics[rule.category]
        pattern = rule.pattern
        negatives = rule.negative_patterns
        cat_candidates = candidates_by_category[rule.category]

        for sent in sentences:
            if pattern.search(sent.text):
                cat_metrics.triggered += 1
                if negatives and any(neg.search(sent.text) for neg in negatives):
                    cat_metrics.vetoed += 1
                    continue
                cat_candidates.append(
                    CandidateSpan(
                        start=sent.start,
                        end=sent.end,
                        category=rule.category,
                        rule_id=rule.rule_id,
                    )
                )

    # Paragraph-level rules
    for rule in paragraph_rules:
        cat_metrics = metrics[rule.category]
        pattern = rule.pattern
        negatives = rule.negative_patterns
        cat_candidates = candidates_by_category[rule.category]

        for para in paragraphs:
            if pattern.search(para.text):
                cat_metrics.triggered += 1
                if negatives and any(neg.search(para.text) for neg in negatives):
                    cat_metrics.vetoed += 1
                    continue
                cat_candidates.append(
                    CandidateSpan(
                        start=para.start,
                        end=para.end,
                        category=rule.category,
                        rule_id=rule.rule_id,
                    )
                )

    # Coalesce per category and map offsets back to original raw_text
    coalesced_all: list[CoalescedSpan] = []
    for category, cat_candidates in candidates_by_category.items():
        merged = coalesce_category_spans(cat_candidates, max_gap=max_gap)
        metrics[category].retained += len(merged)
        coalesced_all.extend(merged)

    coalesced_all.sort(key=lambda sp: (sp.start, sp.end, sp.category))

    results: list[dict[str, Any]] = []
    for span in coalesced_all:
        orig_start, orig_end = map_span_to_raw(span.start, span.end, offset_map)
        if orig_start >= orig_end:
            continue
        extracted_text = raw_text[orig_start:orig_end]
        results.append(
            {
                "id": uuid.uuid4().hex[:10],
                "from_name": "claim_type",
                "to_name": "text",
                "type": "labels",
                "value": {
                    "start": orig_start,
                    "end": orig_end,
                    "text": extracted_text,
                    "labels": [span.category],
                },
                "meta": {
                    "rule_ids": sorted(span.rule_ids),
                },
            }
        )

    return results, dict(metrics)


# ---------------------------------------------------------------------------
# Task & Corpus Loading
# ---------------------------------------------------------------------------


def _read_text_file(path: Path) -> str:
    """Read a UTF-8 filing text file robustly."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def _parse_filing_filename(stem: str) -> tuple[str, str, str]:
    """Parse ``<Company>_<CIK>_<Accession>`` into ``(company, cik, accession)``."""
    parts = stem.rsplit("_", 2)
    if len(parts) == 3:
        return parts[0], parts[1], parts[2]
    if len(parts) == 2:
        return parts[0], parts[1], ""
    return stem, "", ""


def _index_corpus_files(corpus_dir: Path) -> dict[str, Path]:
    """Index raw ``*.txt`` filings in ``corpus_dir`` by multiple lookup keys."""
    index: dict[str, Path] = {}
    if not corpus_dir.is_dir():
        return index

    for txt_path in sorted(corpus_dir.rglob("*.txt")):
        index[txt_path.name] = txt_path
        index[txt_path.stem] = txt_path
        company, cik, accession = _parse_filing_filename(txt_path.stem)
        if accession:
            index[f"acc:{accession}"] = txt_path
        if cik:
            norm_cik = cik.lstrip("0") or "0"
            index.setdefault(f"cik:{norm_cik}", txt_path)
            if company:
                index.setdefault(f"co_cik:{company.lower()}:{norm_cik}", txt_path)
    return index


def _resolve_missing_task_text(
    task_data: dict[str, Any], corpus_index: dict[str, Path]
) -> Optional[str]:
    """Attempt to hydrate ``task_data['text']`` from ``--corpus-dir`` if absent."""
    if not corpus_index:
        return None

    candidate_keys: list[str] = []
    for field_name in ("filename", "file_name", "source_file", "file", "document_id"):
        val = task_data.get(field_name)
        if isinstance(val, str) and val.strip():
            base = Path(val.strip()).name
            candidate_keys.append(base)
            candidate_keys.append(Path(base).stem)

    for acc_field in ("accession", "accession_number", "accession_no"):
        val = task_data.get(acc_field)
        if isinstance(val, str) and val.strip():
            candidate_keys.append(f"acc:{val.strip()}")

    cik_val = task_data.get("cik")
    company_val = task_data.get("company_name") or task_data.get("company")
    if cik_val is not None and str(cik_val).strip():
        norm_cik = str(cik_val).strip().lstrip("0") or "0"
        if isinstance(company_val, str) and company_val.strip():
            candidate_keys.append(f"co_cik:{company_val.strip().lower()}:{norm_cik}")
        candidate_keys.append(f"cik:{norm_cik}")

    for key in candidate_keys:
        if key in corpus_index:
            return _read_text_file(corpus_index[key])

    return None


def _resolve_import_json_path(
    import_json: Path, corpus_dir: Path
) -> Optional[Path]:
    """Locate the Label Studio import JSON with configured fallback resolution."""
    if import_json.is_file():
        return import_json

    fallback_candidates = [
        Path(FALLBACK_IMPORT_JSON),
        corpus_dir / Path(FALLBACK_IMPORT_JSON).name,
    ]
    for candidate in fallback_candidates:
        if candidate.is_file():
            LOGGER.info(
                "Primary import JSON not found (%s); falling back to %s",
                import_json,
                candidate,
            )
            return candidate

    return None


def load_tasks(
    import_json: Path, corpus_dir: Path, limit: Optional[int] = None
) -> tuple[list[dict[str, Any]], str]:
    """Load filing tasks from Label Studio JSON or raw corpus text files.

    Returns:
        A tuple ``(tasks, source_description)`` where each task contains
        ``id`` and ``data`` (with ``data['text']`` guaranteed to be a string).
    """
    resolved_json = _resolve_import_json_path(import_json, corpus_dir)
    corpus_index = _index_corpus_files(corpus_dir)

    tasks: list[dict[str, Any]] = []

    if resolved_json is not None:
        with resolved_json.open("r", encoding="utf-8-sig") as handle:
            raw_tasks = json.load(handle)

        if not isinstance(raw_tasks, list):
            raise ValueError(
                f"Expected a JSON array of Label Studio tasks in {resolved_json}."
            )

        if limit is not None:
            raw_tasks = raw_tasks[:limit]

        for idx, raw_task in enumerate(raw_tasks, start=1):
            if not isinstance(raw_task, dict):
                continue
            task_id = raw_task.get("id", idx)
            task_data = dict(raw_task.get("data") or {})

            text = task_data.get("text")
            is_path_or_url = isinstance(text, str) and (
                text.startswith(("/data/local-files/", "/data/", "http://", "https://"))
                or text.strip().endswith((".txt", ".htm", ".html"))
                or (len(text) < 500 and (text.startswith(("/", "\\")) or text.endswith((".txt", ".htm"))))
            )

            if not isinstance(text, str) or not text or is_path_or_url:
                hydrated = None
                if is_path_or_url and isinstance(text, str):
                    raw_filename = text.split("?d=")[-1].strip()
                    fname = Path(raw_filename).name
                    if fname in corpus_index:
                        hydrated = _read_text_file(corpus_index[fname])
                    elif Path(fname).stem in corpus_index:
                        hydrated = _read_text_file(corpus_index[Path(fname).stem])

                if hydrated is None:
                    hydrated = _resolve_missing_task_text(task_data, corpus_index)

                if hydrated is not None:
                    task_data["text"] = hydrated
                elif not is_path_or_url:
                    task_data["text"] = text if isinstance(text, str) else ""
                else:
                    LOGGER.warning(
                        "Task id=%s has file URL '%s' but no matching file in %s.",
                        task_id,
                        text,
                        corpus_dir,
                    )
                    task_data["text"] = ""

            tasks.append({"id": task_id, "data": task_data})

        return tasks, str(resolved_json)

    # Fallback: build synthetic Label Studio tasks directly from --corpus-dir
    if not corpus_dir.is_dir():
        raise FileNotFoundError(
            f"Neither import JSON ({import_json} / {FALLBACK_IMPORT_JSON}) "
            f"nor corpus directory ({corpus_dir}) could be found."
        )

    txt_files = sorted(corpus_dir.glob("*.txt"))
    if not txt_files:
        raise FileNotFoundError(
            f"No import JSON found and no '*.txt' filings present in {corpus_dir}."
        )

    if limit is not None:
        txt_files = txt_files[:limit]

    LOGGER.info(
        "No Label Studio import JSON found; constructing tasks from %d files in %s",
        len(txt_files),
        corpus_dir,
    )

    for idx, txt_path in enumerate(txt_files, start=1):
        company, cik, accession = _parse_filing_filename(txt_path.stem)
        tasks.append(
            {
                "id": idx,
                "data": {
                    "company_name": company,
                    "cik": cik,
                    "accession": accession,
                    "filing_period": "",
                    "filename": txt_path.name,
                    "text": _read_text_file(txt_path),
                },
            }
        )

    return tasks, f"{corpus_dir} (*.txt)"


# ---------------------------------------------------------------------------
# Multiprocessing Worker Context
# ---------------------------------------------------------------------------

_WORKER_SENTENCE_RULES: list[CompiledRule] = []
_WORKER_PARAGRAPH_RULES: list[CompiledRule] = []
_WORKER_MAX_GAP: int = DEFAULT_MAX_GAP


def _init_worker(rule_specs: Sequence[RuleSpec], max_gap: int) -> None:
    """Compile CG-MRS rules once per worker process."""
    global _WORKER_SENTENCE_RULES, _WORKER_PARAGRAPH_RULES, _WORKER_MAX_GAP
    _WORKER_SENTENCE_RULES, _WORKER_PARAGRAPH_RULES = compile_rules(rule_specs)
    _WORKER_MAX_GAP = max_gap


def _process_task_worker(
    task: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, CategoryMetrics]]:
    """Worker entrypoint: run CG-MRS matching on a single task."""
    task_id = task["id"]
    task_data = task["data"]
    raw_text = task_data.get("text", "")

    result_items, metrics = match_filing_text(
        raw_text=raw_text,
        sentence_rules=_WORKER_SENTENCE_RULES,
        paragraph_rules=_WORKER_PARAGRAPH_RULES,
        max_gap=_WORKER_MAX_GAP,
    )

    prediction_record = {
        "id": task_id,
        "data": task_data,
        "predictions": [
            {
                "model_version": MODEL_VERSION,
                "result": result_items,
            }
        ],
    }
    return prediction_record, metrics


def run_matching_pipeline(
    tasks: Sequence[dict[str, Any]],
    rule_specs: Sequence[RuleSpec],
    workers: int,
    max_gap: int,
) -> tuple[list[dict[str, Any]], dict[str, CategoryMetrics]]:
    """Run CG-MRS matching across all tasks, preserving input order."""
    predictions: list[dict[str, Any]] = []
    aggregate_metrics: dict[str, CategoryMetrics] = defaultdict(CategoryMetrics)

    if not tasks:
        return predictions, aggregate_metrics

    effective_workers = max(1, min(workers, len(tasks)))

    if effective_workers == 1:
        sentence_rules, paragraph_rules = compile_rules(rule_specs)
        for task in tasks:
            result_items, task_metrics = match_filing_text(
                raw_text=task["data"].get("text", ""),
                sentence_rules=sentence_rules,
                paragraph_rules=paragraph_rules,
                max_gap=max_gap,
            )
            predictions.append(
                {
                    "id": task["id"],
                    "data": task["data"],
                    "predictions": [
                        {
                            "model_version": MODEL_VERSION,
                            "result": result_items,
                        }
                    ],
                }
            )
            for cat, cat_m in task_metrics.items():
                aggregate_metrics[cat].merge(cat_m)
    else:
        with ProcessPoolExecutor(
            max_workers=effective_workers,
            initializer=_init_worker,
            initargs=(rule_specs, max_gap),
        ) as executor:
            for prediction_record, task_metrics in executor.map(
                _process_task_worker, tasks
            ):
                predictions.append(prediction_record)
                for cat, cat_m in task_metrics.items():
                    aggregate_metrics[cat].merge(cat_m)

    return predictions, dict(aggregate_metrics)


# ---------------------------------------------------------------------------
# Diagnostics & CLI
# ---------------------------------------------------------------------------


def _ordered_categories(
    rule_specs: Sequence[RuleSpec], metrics: dict[str, CategoryMetrics]
) -> list[str]:
    """Return canonical categories first, followed by any additional categories."""
    present = {spec.category for spec in rule_specs} | set(metrics.keys())
    ordered = [cat for cat in CANONICAL_CATEGORIES if cat in present]
    extras = sorted(cat for cat in present if cat not in CANONICAL_CATEGORIES)
    return ordered + extras


def format_summary_table(
    *,
    filings_processed: int,
    rule_specs: Sequence[RuleSpec],
    metrics: dict[str, CategoryMetrics],
    elapsed_seconds: float,
    rulebook_path: Path,
    input_source: str,
    output_path: Path,
    workers: int,
    max_gap: int,
) -> str:
    """Build a publication-ready ASCII diagnostic summary table."""
    categories = _ordered_categories(rule_specs, metrics)
    sent_count = sum(1 for r in rule_specs if r.expansion_mode == "sentence")
    para_count = len(rule_specs) - sent_count

    header_cols = (
        f"{'Category':<22} | {'Triggered':>10} | {'Vetoed':>10} | "
        f"{'Veto Eff. %':>11} | {'Retained Spans':>14}"
    )
    divider = "-" * len(header_cols)
    thick_divider = "=" * len(header_cols)

    lines = [
        thick_divider,
        "STAGE 3 CG-MRS MATCHING DIAGNOSTICS SUMMARY",
        thick_divider,
        f"Model Version     : {MODEL_VERSION}",
        f"Rulebook          : {rulebook_path} ({len(rule_specs)} rules: "
        f"{sent_count} sentence, {para_count} paragraph)",
        f"Input Source      : {input_source}",
        f"Output JSON       : {output_path}",
        f"Filings Processed : {filings_processed} (workers={workers}, max_gap={max_gap})",
        divider,
        header_cols,
        divider,
    ]

    total_triggered = 0
    total_vetoed = 0
    total_retained = 0

    for category in categories:
        cat_m = metrics.get(category, CategoryMetrics())
        veto_pct = (
            (cat_m.vetoed / cat_m.triggered * 100.0) if cat_m.triggered > 0 else 0.0
        )
        total_triggered += cat_m.triggered
        total_vetoed += cat_m.vetoed
        total_retained += cat_m.retained

        lines.append(
            f"{category:<22} | {cat_m.triggered:>10,d} | {cat_m.vetoed:>10,d} | "
            f"{veto_pct:>10.2f}% | {cat_m.retained:>14,d}"
        )

    total_veto_pct = (
        (total_vetoed / total_triggered * 100.0) if total_triggered > 0 else 0.0
    )
    throughput = filings_processed / elapsed_seconds if elapsed_seconds > 0 else 0.0

    lines.extend(
        [
            divider,
            f"{'TOTAL':<22} | {total_triggered:>10,d} | {total_vetoed:>10,d} | "
            f"{total_veto_pct:>10.2f}% | {total_retained:>14,d}",
            thick_divider,
            f"Elapsed Time      : {elapsed_seconds:.2f}s ({throughput:.2f} filings/sec)",
            thick_divider,
        ]
    )
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    """Parse command-line interface arguments."""
    parser = argparse.ArgumentParser(
        description=(
            "Execute Stage 3 CG-MRS rulebook matching against SEC Form 10-K "
            "filings and write Label Studio-compatible predictions JSON."
        )
    )
    parser.add_argument(
        "--rulebook",
        type=Path,
        default=Path(DEFAULT_RULEBOOK),
        help=f"Path to synthesized CG-MRS rulebook JSON (default: {DEFAULT_RULEBOOK}).",
    )
    parser.add_argument(
        "--corpus-dir",
        type=Path,
        default=Path(DEFAULT_CORPUS_DIR),
        help=f"Path to raw seed 10-K text filings directory (default: {DEFAULT_CORPUS_DIR}).",
    )
    parser.add_argument(
        "--import-json",
        type=Path,
        default=Path(DEFAULT_IMPORT_JSON),
        help=(
            f"Path to Label Studio import tasks JSON (default: {DEFAULT_IMPORT_JSON}; "
            f"falls back to {FALLBACK_IMPORT_JSON} if absent)."
        ),
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path(DEFAULT_OUTPUT_JSON),
        help=(
            "Path to write Label Studio predictions JSON "
            f"(default: {DEFAULT_OUTPUT_JSON})."
        ),
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Number of parallel worker processes (default: {DEFAULT_WORKERS}).",
    )
    parser.add_argument(
        "--max-gap",
        type=int,
        default=DEFAULT_MAX_GAP,
        help=(
            "Maximum character gap for coalescing adjacent/overlapping "
            f"same-category spans (default: {DEFAULT_MAX_GAP})."
        ),
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional integer limit on number of filings to process for quick testing.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stderr,
    )
    args = parse_args(argv)

    if args.workers < 1:
        LOGGER.error("--workers must be >= 1 (received %d).", args.workers)
        return 2
    if args.max_gap < 0:
        LOGGER.error("--max-gap must be >= 0 (received %d).", args.max_gap)
        return 2
    if args.limit is not None and args.limit < 0:
        LOGGER.error("--limit must be >= 0 (received %d).", args.limit)
        return 2

    start_time = time.perf_counter()

    # 1. Load & validate rulebook (fail fast before spawning workers)
    rule_specs = load_rulebook(args.rulebook)
    compile_rules(rule_specs)
    LOGGER.info("Validated and compiled %d CG-MRS rules from %s", len(rule_specs), args.rulebook)

    # 2. Load tasks and filing texts
    tasks, input_source = load_tasks(
        import_json=args.import_json,
        corpus_dir=args.corpus_dir,
        limit=args.limit,
    )
    LOGGER.info("Loaded %d filing task(s) from %s", len(tasks), input_source)

    # 3. Execute parallel CG-MRS matching & coalescing
    predictions, aggregate_metrics = run_matching_pipeline(
        tasks=tasks,
        rule_specs=rule_specs,
        workers=args.workers,
        max_gap=args.max_gap,
    )

    # 4. Write Label Studio predictions JSON
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    with args.output_json.open("w", encoding="utf-8") as handle:
        json.dump(predictions, handle, ensure_ascii=False, indent=2)

    elapsed = time.perf_counter() - start_time

    # 5. Print summary diagnostics table
    summary = format_summary_table(
        filings_processed=len(tasks),
        rule_specs=rule_specs,
        metrics=aggregate_metrics,
        elapsed_seconds=elapsed,
        rulebook_path=args.rulebook,
        input_source=input_source,
        output_path=args.output_json,
        workers=args.workers,
        max_gap=args.max_gap,
    )
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())