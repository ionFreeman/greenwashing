#!/usr/bin/env python3
"""Stage 3/4 Counterexample-Guided Regular Expression Synthesis (CoGRES) Matching Engine.

Executes a synthesized Stage 3 CoGRES rulebook against SEC Form 10-K filings to
produce deterministic, UTF-8-aligned Label Studio-compatible prediction JSON files
ready for downstream evaluation by ``src/evaluate_pipeline_rounds.py`` alongside
comprehensive per-rule, per-category, and runtime benchmark telemetry.

Architecture:
  1. Input resolution: loads Label Studio tasks from ``--import-json`` (defaulting
     to ``seed_set/greenwashing-humanannotated-integrated.json`` with fallback to
     ``seed_set/label_studio_import.json`` or raw ``*.txt`` filings in
     ``--corpus-dir``) and validates/compiles CoGRES rules.
  2. Offset-preserving normalization & hierarchical segmentation: reads raw files
     with ``newline=""`` so CRLF/CR line endings are preserved prior to mapping,
     normalizes line endings to LF while maintaining an exact index map back to
     original characters, and segments each filing into paragraphs and
     abbreviation-aware, pipe-table-aware sentences.
  3. Modular matching & negative-pattern veto engine: evaluates primary regex
     rules at sentence or paragraph granularity, applies rule-specific
     negative-pattern vetoes, and records per-rule firing counts and latency.
  4. Overlap deduplication & optional coalescing: defaults to strict overlap-only
     deduplication (``--max-gap -1``, merging only when ``cand.start < current.end``)
     so uncoalesced Bidirectional Span/Byte coverage in
     ``evaluate_pipeline_rounds.py`` remains strictly apples-to-apples with Stage 2
     local LLM runs. Pass ``--max-gap >= 0`` only if explicit pre-coalescing is
     desired.
  5. Lean parallel execution & benchmark telemetry: streams only ``(task_id, text)``
     into worker processes, emits deterministic SHA-1 span IDs, writes an optional
     compact/text-omitted JSON for 2,478-filing Stage 4 scale, and publishes
     structured runtime metrics directly comparable to Stage 1 Cloud Gemini and
     Stage 2 Local Qwen timings.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import platform
import re
import socket
import statistics
import sys
import time
from typing import Any, Optional, Sequence


# ---------------------------------------------------------------------------
# Constants & Defaults
# ---------------------------------------------------------------------------

MODEL_VERSION = "stage3_cogres_v1"

DEFAULT_RULEBOOK = "rulebooks/stage3_cogres_rulebook.json"
DEFAULT_CORPUS_DIR = "seed_set"
DEFAULT_IMPORT_JSON = "seed_set/greenwashing-humanannotated-integrated.json"
FALLBACK_IMPORT_JSON = "seed_set/label_studio_import.json"
DEFAULT_OUTPUT_JSON = "seed_set/stage3_cogres_seed_predictions.json"
DEFAULT_WORKERS = 8
# -1 = strict overlap deduplication only (uncoalesced for apples-to-apples
# Bidirectional Span/Byte scoring in evaluate_pipeline_rounds.py)
DEFAULT_MAX_GAP = -1

# Verified Chapter 4 LLM reference benchmarks (seconds per 10-K filing)
# used for direct end-to-end runtime speedup comparisons.
LLM_BENCHMARK_SEC_PER_FILING: dict[str, float] = {
    "stage1_cloud_gemini": 110.4,          # Gemini 4 Argon & 3.1 Pro (7 REST batches)
    "stage2_r2_iter3_qwen_rtx4060": 45.6,  # Qwen 2.5 7B Q4_K_M, Round 2 Winner (Table 17)
    "stage2_r3_iter2_qwen_rtx4060": 39.2,  # Qwen 2.5 7B Q4_K_M, Round 3 Winner (Section 4.7)
}
# Exhaustive 5-year S&P 500 production corpus count confirmed by completeness audit
FULL_CORPUS_FILING_COUNT = 2478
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
        "inc", "corp", "co", "ltd", "llc", "llp", "lp", "plc", "pty", "pte",
        "bros", "assn", "assoc", "mfg", "mgmt", "intl", "natl", "gmbh", "srl",
        # Months
        "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept",
        "oct", "nov", "dec",
        # Titles & honorifics
        "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "rev", "hon", "gov",
        "sen", "rep", "gen", "col", "pres",
        # Reference, measurement, & SEC filing terms
        "no", "nos", "vs", "v", "approx", "est", "etc", "al", "fig", "figs",
        "ref", "refs", "vol", "vols", "art", "sec", "secs", "subsec", "par",
        "para", "paras", "ch", "pp", "pg", "ex", "exh", "sched", "stmt",
        "reg", "regs", "pub", "dept", "div", "dist", "st", "ave", "blvd",
        "rd", "ste", "mt", "ft", "sq", "min", "max", "avg", "tel", "ext",
        "ed", "eds", "ann", "supp", "amend", "cf", "ibid", "op", "cit",
    }
)

# High-confidence sentence-initial words used to resolve ambiguous boundaries
# immediately following abbreviations/acronyms such as "U.S." or "Inc.".
# Note: "Climate" and "Management" are intentionally excluded so noun phrases
# like "U.S. Climate Alliance" or "U.S. Management" are never split mid-phrase.
SENTENCE_STARTERS: frozenset[str] = frozenset(
    {
        "The", "We", "Our", "In", "As", "At", "On", "By", "For", "To",
        "Under", "During", "Through", "Throughout", "Pursuant", "Accordingly",
        "Additionally", "Although", "Because", "Certain", "Consequently",
        "Furthermore", "Given", "However", "If", "It", "Moreover",
        "Nevertheless", "Overall", "Since", "Such", "There", "Therefore",
        "These", "They", "This", "Thus", "While", "With", "Within",
    }
)

# Precompiled regexes for document segmentation
_PARAGRAPH_SPLIT_RE = re.compile(r"\n[ \t]*\n+")
_BULLET_LINE_RE = re.compile(
    r"^(?:[*\u2022\u25aa\u25cf\u25cb\u25e6\u25a0\u25a1\u25ba\u25b6\-\u2013\u2014]\s+|\([a-zA-Z0-9]{1,3}\)\s+|\d{1,3}[.)]\s+)"
)
_DIVIDER_LINE_RE = re.compile(r"^[=\-_]{5,}$")
_TERMINAL_LINE_PUNCT_RE = re.compile(r"[.!?][\"'’”\)\]]*$")
_SEC_ITEM_HEADING_RE = re.compile(
    r"^(?:ITEM\s+\d+[A-Z]?\.?\b|PART\s+[IVX]+\b|NOTE\s+\d+\b|TABLE\s+OF\s+CONTENTS\b)",
    re.IGNORECASE,
)
_SENT_CANDIDATE_RE = re.compile(r"([.!?]+)(?:[\"'’”\)\]]+)?(?=\s+|$)")
_DOTTED_ACRONYM_RE = re.compile(r"(?:^|[\s(\[\"'“])(?:[A-Za-z]\.){2,}$")
_SECTION_HEADER_RE = re.compile(
    r"(?:^|\s)(?:Item|Part|Note|Section|Article|Exhibit|Schedule|Table|Figure)\s+[0-9A-Za-z]{1,4}\.$",
    re.IGNORECASE,
)
_LEADING_LIST_NUM_RE = re.compile(r"^(?:\(?\d{1,3}|[A-Za-z])\.$")
_WORD_BEFORE_DOT_RE = re.compile(r"([A-Za-z]+)\.$")
_SINGLE_UPPER_INITIAL_RE = re.compile(r"(?:^|[\s(\[\"'“])[A-Z]\.$")
_NEXT_TOKEN_RE = re.compile(r"[\"'(\[“‘]*([A-Za-z0-9]+)")
_FILING_DATE_RE = re.compile(r"(20\d{2}-\d{2}-\d{2}|FY20\d{2}|20\d{2})")
_ACCESSION_YEAR_RE = re.compile(r"\d{10}-(\d{2})-\d{6}")

LOGGER = logging.getLogger("stage3_cogres_matching")


# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RuleSpec:
    """Serializable representation of a CoGRES rule."""

    rule_id: str
    category: str
    pattern: str
    negative_patterns: tuple[str, ...]
    expansion_mode: str


@dataclass(frozen=True)
class CompiledRule:
    """Precompiled CoGRES rule ready for high-throughput matching."""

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
class MergedSpan:
    """Deduplicated or coalesced same-category span retaining triggering rule IDs."""

    start: int
    end: int
    category: str
    rule_ids: set[str] = field(default_factory=set)


@dataclass
class CategoryMetrics:
    """Per-category diagnostic counters."""

    triggered: int = 0
    vetoed: int = 0
    non_vetoed_candidates: int = 0
    retained: int = 0
    active_filings: int = 0

    def merge(self, other: CategoryMetrics) -> None:
        self.triggered += other.triggered
        self.vetoed += other.vetoed
        self.non_vetoed_candidates += other.non_vetoed_candidates
        self.retained += other.retained
        self.active_filings += other.active_filings


@dataclass
class RuleMetrics:
    """Per-rule diagnostic counters and execution timing."""

    rule_id: str
    category: str
    expansion_mode: str
    triggered: int = 0
    vetoed: int = 0
    retained_contributions: int = 0
    active_filings: int = 0
    elapsed_sec: float = 0.0

    def merge(self, other: RuleMetrics) -> None:
        self.triggered += other.triggered
        self.vetoed += other.vetoed
        self.retained_contributions += other.retained_contributions
        self.active_filings += other.active_filings
        self.elapsed_sec += other.elapsed_sec


@dataclass
class DocRuntimeRecord:
    """Per-filing execution timing and volume record for latency auditing."""

    task_id: Any
    company_name: str
    accession: str
    utf8_bytes: int
    char_count: int
    paragraph_count: int
    sentence_count: int
    retained_spans: int
    elapsed_sec: float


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
            extracted = []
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


def load_rulebook(
    rulebook_path: Path, *, allow_custom_categories: bool = False
) -> list[RuleSpec]:
    """Load and validate CoGRES rule specifications from JSON."""
    if not rulebook_path.is_file():
        raise FileNotFoundError(f"Rulebook file not found: {rulebook_path}")

    with rulebook_path.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)

    raw_entries = _extract_raw_rule_entries(payload)
    if not raw_entries:
        raise ValueError(f"Rulebook contains zero rules: {rulebook_path}")

    canonical_set = set(CANONICAL_CATEGORIES)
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
        if not allow_custom_categories and category not in canonical_set:
            raise ValueError(
                f"Rule '{rule_id}' has unknown category='{category}'. "
                f"Expected one of {CANONICAL_CATEGORIES} "
                "(or pass --allow-custom-categories)."
            )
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


def _is_pipe_table_line(line: str) -> bool:
    """Return True if a line represents a pipe-delimited SEC table row."""
    return line.strip().count("|") >= 2


def _should_break_single_newline(prev_stripped: str, next_stripped: str) -> bool:
    """Decide whether a single LF between two non-empty lines begins a new paragraph.

    HTML-derived SEC Form 10-K text files typically separate consecutive ``<p>``
    blocks and Risk Factor bullets with a single newline rather than a blank line.
    This heuristic splits those structural boundaries while keeping:
      - hard-wrapped mid-sentence prose lines intact, and
      - short unpunctuated headings attached to their immediate explanatory paragraph.
    """
    if not prev_stripped or not next_stripped:
        return True

    # 1. Pipe-delimited table rows or visual ASCII dividers are always standalone blocks
    if (
        _is_pipe_table_line(prev_stripped)
        or _is_pipe_table_line(next_stripped)
        or _DIVIDER_LINE_RE.match(prev_stripped)
        or _DIVIDER_LINE_RE.match(next_stripped)
    ):
        return True

    # 2. Bulleted / enumerated Risk Factor items or formal SEC structural headings
    if _BULLET_LINE_RE.match(next_stripped) or _SEC_ITEM_HEADING_RE.match(next_stripped):
        return True

    # 3. Previous line ends cleanly with sentence-terminal punctuation (., !, ?)
    #    and next line does NOT begin with a lowercase continuation character
    if _TERMINAL_LINE_PUNCT_RE.search(prev_stripped):
        first_char = next_stripped[0]
        if not first_char.islower():
            return True

    return False


def _split_block_on_single_newlines(block: TextSpan) -> list[TextSpan]:
    """Refine a blank-line-delimited block into structural single-newline paragraphs."""
    if "\n" not in block.text:
        return [block]

    block_text = block.text
    block_offset = block.start
    lines = block_text.splitlines(keepends=True)
    if len(lines) <= 1:
        return [block]

    sub_paragraphs: list[TextSpan] = []
    seg_start = 0
    seg_end = len(lines[0])
    prev_stripped = lines[0].strip()
    cursor = seg_end

    for line in lines[1:]:
        line_start = cursor
        line_end = cursor + len(line)
        cursor = line_end
        next_stripped = line.strip()

        if _should_break_single_newline(prev_stripped, next_stripped):
            trimmed = _trim_span(block_text, seg_start, seg_end)
            if trimmed is not None:
                sub_paragraphs.append(
                    TextSpan(
                        start=block_offset + trimmed.start,
                        end=block_offset + trimmed.end,
                        text=trimmed.text,
                    )
                )
            seg_start = line_start
            seg_end = line_end
        else:
            seg_end = line_end

        if next_stripped:
            prev_stripped = next_stripped

    trimmed = _trim_span(block_text, seg_start, seg_end)
    if trimmed is not None:
        sub_paragraphs.append(
            TextSpan(
                start=block_offset + trimmed.start,
                end=block_offset + trimmed.end,
                text=trimmed.text,
            )
        )

    return sub_paragraphs if sub_paragraphs else [block]


def segment_paragraphs(norm_text: str) -> list[TextSpan]:
    """Segment normalized filing text into structural paragraphs.

    Splits first on blank lines (``\\n[ \\t]*\\n+``), then refines multi-line
    blocks across single-newline HTML paragraph breaks, bulleted Risk Factor
    items, SEC section headings, and pipe-table rows while preserving exact
    document-level ``[start, end)`` offsets.
    """
    paragraphs: list[TextSpan] = []
    cursor = 0

    for sep_match in _PARAGRAPH_SPLIT_RE.finditer(norm_text):
        block = _trim_span(norm_text, cursor, sep_match.start())
        if block is not None:
            paragraphs.extend(_split_block_on_single_newlines(block))
        cursor = sep_match.end()

    tail = _trim_span(norm_text, cursor, len(norm_text))
    if tail is not None:
        paragraphs.extend(_split_block_on_single_newlines(tail))

    return paragraphs


def _split_pipe_table_chunks(para: TextSpan) -> list[TextSpan]:
    """Isolate pipe-delimited table rows as discrete sub-blocks inside a paragraph.

    Prevents multi-row SEC pipe tables lacking trailing periods from collapsing
    into a single oversized sentence where unrelated rows could trigger
    negative-pattern vetoes. Normal wrapped prose lines without pipes remain intact.
    """
    if "|" not in para.text or "\n" not in para.text:
        return [para]

    para_text = para.text
    para_offset = para.start
    lines = para_text.splitlines(keepends=True)
    chunks: list[TextSpan] = []

    prose_start: Optional[int] = None
    prose_end: int = 0
    cursor = 0

    for line in lines:
        line_start = cursor
        line_end = cursor + len(line)
        cursor = line_end

        if _is_pipe_table_line(line):
            if prose_start is not None:
                trimmed = _trim_span(para_text, prose_start, prose_end)
                if trimmed is not None:
                    chunks.append(
                        TextSpan(
                            start=para_offset + trimmed.start,
                            end=para_offset + trimmed.end,
                            text=trimmed.text,
                        )
                    )
                prose_start = None
            trimmed_row = _trim_span(para_text, line_start, line_end)
            if trimmed_row is not None:
                chunks.append(
                    TextSpan(
                        start=para_offset + trimmed_row.start,
                        end=para_offset + trimmed_row.end,
                        text=trimmed_row.text,
                    )
                )
        else:
            if prose_start is None:
                prose_start = line_start
            prose_end = line_end

    if prose_start is not None:
        trimmed = _trim_span(para_text, prose_start, prose_end)
        if trimmed is not None:
            chunks.append(
                TextSpan(
                    start=para_offset + trimmed.start,
                    end=para_offset + trimmed.end,
                    text=trimmed.text,
                )
            )

    return chunks if chunks else [para]


def _is_sentence_boundary(
    block_text: str,
    sent_local_start: int,
    punct: str,
    punct_end: int,
    match_end: int,
) -> bool:
    """Determine whether a candidate punctuation match closes a sentence."""
    block_len = len(block_text)

    # End of block always closes the current sentence
    rest_start = match_end
    while rest_start < block_len and block_text[rest_start].isspace():
        rest_start += 1
    if rest_start >= block_len:
        return True

    # Look ahead at the first token following the punctuation + whitespace
    next_char = block_text[rest_start]
    next_token_match = _NEXT_TOKEN_RE.match(block_text, rest_start)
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

    prefix = block_text[sent_local_start:punct_end]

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
            if next_char.isdigit() or next_char in ("(", "[", '"', "'", "\u201c"):
                return False
            if prev_lower in {"inc", "corp", "co", "ltd", "llc", "llp", "lp", "plc", "etc"}:
                return next_token in SENTENCE_STARTERS
            return False

    return True


def segment_sentences(para: TextSpan) -> list[TextSpan]:
    """Segment a paragraph into sentences (and discrete pipe-table rows)."""
    sentences: list[TextSpan] = []

    for block in _split_pipe_table_chunks(para):
        if _is_pipe_table_line(block.text):
            sentences.append(block)
            continue

        block_text = block.text
        block_offset = block.start
        local_start = 0

        for match in _SENT_CANDIDATE_RE.finditer(block_text):
            punct = match.group(1)
            punct_end = match.end(1)
            match_end = match.end()

            if _is_sentence_boundary(block_text, local_start, punct, punct_end, match_end):
                trimmed = _trim_span(block_text, local_start, match_end)
                if trimmed is not None:
                    sentences.append(
                        TextSpan(
                            start=block_offset + trimmed.start,
                            end=block_offset + trimmed.end,
                            text=trimmed.text,
                        )
                    )
                local_start = match_end

        if local_start < len(block_text):
            trimmed = _trim_span(block_text, local_start, len(block_text))
            if trimmed is not None:
                sentences.append(
                    TextSpan(
                        start=block_offset + trimmed.start,
                        end=block_offset + trimmed.end,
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
# Matching, Vetoing, Deduplication/Coalescing, & Prediction Formatting
# ---------------------------------------------------------------------------


def merge_category_spans(
    candidates: Sequence[CandidateSpan], max_gap: int
) -> list[MergedSpan]:
    """Sort and deduplicate/coalesce same-category spans.

    Semantics:
      - ``max_gap < 0`` (default): strict overlap deduplication only. Merges
        two spans iff ``cand.start < current.end`` (identical or overlapping
        character ranges), keeping adjacent non-overlapping sentences separate
        for apples-to-apples Bidirectional Span/Byte evaluation.
      - ``max_gap >= 0``: coalesces overlapping or adjacent spans whenever
        ``cand.start - current.end <= max_gap``.
    """
    if not candidates:
        return []

    ordered = sorted(candidates, key=lambda span: (span.start, span.end))
    merged: list[MergedSpan] = []

    current = MergedSpan(
        start=ordered[0].start,
        end=ordered[0].end,
        category=ordered[0].category,
        rule_ids={ordered[0].rule_id},
    )

    for cand in ordered[1:]:
        should_merge = (
            (cand.start < current.end)
            if max_gap < 0
            else (cand.start - current.end <= max_gap)
        )
        if should_merge:
            if cand.end > current.end:
                current.end = cand.end
            current.rule_ids.add(cand.rule_id)
        else:
            merged.append(current)
            current = MergedSpan(
                start=cand.start,
                end=cand.end,
                category=cand.category,
                rule_ids={cand.rule_id},
            )

    merged.append(current)
    return merged


def _deterministic_span_id(
    task_id: Any, category: str, orig_start: int, orig_end: int
) -> str:
    """Generate a reproducible 10-hex-character span ID across repeat runs."""
    digest = hashlib.sha1(
        f"{task_id}:{category}:{orig_start}:{orig_end}".encode("utf-8")
    ).hexdigest()
    return digest[:10]


def match_filing_text(
    task_id: Any,
    raw_text: str,
    sentence_rules: Sequence[CompiledRule],
    paragraph_rules: Sequence[CompiledRule],
    max_gap: int,
) -> tuple[
    list[dict[str, Any]],
    dict[str, CategoryMetrics],
    dict[str, RuleMetrics],
    tuple[int, int, int, int, float],
]:
    """Execute Stage 3 CoGRES matching and vetoing on a single 10-K filing.

    Returns:
        ``(result_items, cat_metrics, rule_metrics, doc_stats)`` where
        ``doc_stats = (utf8_bytes, char_count, paragraph_count, sentence_count, elapsed_sec)``.
    """
    doc_t0 = time.perf_counter()
    cat_metrics: dict[str, CategoryMetrics] = defaultdict(CategoryMetrics)
    rule_metrics: dict[str, RuleMetrics] = {
        r.rule_id: RuleMetrics(
            rule_id=r.rule_id, category=r.category, expansion_mode=r.expansion_mode
        )
        for r in (*sentence_rules, *paragraph_rules)
    }

    if not raw_text or not raw_text.strip():
        elapsed = time.perf_counter() - doc_t0
        return [], {}, rule_metrics, (0, len(raw_text or ""), 0, 0, elapsed)

    utf8_bytes = len(raw_text.encode("utf-8"))
    norm_text, offset_map = normalize_text_with_offset_map(raw_text)
    paragraphs, sentences = segment_document(norm_text)

    candidates_by_category: dict[str, list[CandidateSpan]] = defaultdict(list)

    # Sentence-level rules
    for rule in sentence_rules:
        r_t0 = time.perf_counter()
        c_met = cat_metrics[rule.category]
        r_met = rule_metrics[rule.rule_id]
        pattern = rule.pattern
        negatives = rule.negative_patterns
        cat_candidates = candidates_by_category[rule.category]

        for sent in sentences:
            if pattern.search(sent.text):
                c_met.triggered += 1
                r_met.triggered += 1
                if negatives and any(neg.search(sent.text) for neg in negatives):
                    c_met.vetoed += 1
                    r_met.vetoed += 1
                    continue
                c_met.non_vetoed_candidates += 1
                cat_candidates.append(
                    CandidateSpan(
                        start=sent.start,
                        end=sent.end,
                        category=rule.category,
                        rule_id=rule.rule_id,
                    )
                )
        r_met.elapsed_sec += time.perf_counter() - r_t0

    # Paragraph-level rules
    for rule in paragraph_rules:
        r_t0 = time.perf_counter()
        c_met = cat_metrics[rule.category]
        r_met = rule_metrics[rule.rule_id]
        pattern = rule.pattern
        negatives = rule.negative_patterns
        cat_candidates = candidates_by_category[rule.category]

        for para in paragraphs:
            if pattern.search(para.text):
                c_met.triggered += 1
                r_met.triggered += 1
                if negatives and any(neg.search(para.text) for neg in negatives):
                    c_met.vetoed += 1
                    r_met.vetoed += 1
                    continue
                c_met.non_vetoed_candidates += 1
                cat_candidates.append(
                    CandidateSpan(
                        start=para.start,
                        end=para.end,
                        category=rule.category,
                        rule_id=rule.rule_id,
                    )
                )
        r_met.elapsed_sec += time.perf_counter() - r_t0

    # Deduplicate (or optionally coalesce) per category and map offsets back to raw_text
    merged_all: list[MergedSpan] = []
    active_rule_ids_in_doc: set[str] = set()

    for category, cat_candidates in candidates_by_category.items():
        merged = merge_category_spans(cat_candidates, max_gap=max_gap)
        if merged:
            cat_metrics[category].retained += len(merged)
            cat_metrics[category].active_filings = 1
            for sp in merged:
                for rid in sp.rule_ids:
                    rule_metrics[rid].retained_contributions += 1
                    active_rule_ids_in_doc.add(rid)
        merged_all.extend(merged)

    for rid in active_rule_ids_in_doc:
        rule_metrics[rid].active_filings = 1

    merged_all.sort(key=lambda sp: (sp.start, sp.end, sp.category))

    results: list[dict[str, Any]] = []
    for span in merged_all:
        orig_start, orig_end = map_span_to_raw(span.start, span.end, offset_map)
        if orig_start >= orig_end:
            continue
        extracted_text = raw_text[orig_start:orig_end]
        results.append(
            {
                "id": _deterministic_span_id(task_id, span.category, orig_start, orig_end),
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

    elapsed = time.perf_counter() - doc_t0
    return (
        results,
        dict(cat_metrics),
        rule_metrics,
        (utf8_bytes, len(raw_text), len(paragraphs), len(sentences), elapsed),
    )


# ---------------------------------------------------------------------------
# Task & Corpus Loading
# ---------------------------------------------------------------------------


def _read_text_file(path: Path) -> str:
    """Read a UTF-8 filing text file while preserving exact raw CRLF/LF bytes."""
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return handle.read()
    except UnicodeDecodeError:
        with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
            return handle.read()


def _parse_filing_filename(stem: str) -> tuple[str, str, str, str]:
    """Parse ``<Company>_<CIK>_<Accession>`` into ``(company, cik, accession, filing_period)``."""
    parts = stem.rsplit("_", 2)
    if len(parts) == 3:
        company, cik, accession = parts[0], parts[1], parts[2]
    elif len(parts) == 2:
        company, cik, accession = parts[0], parts[1], ""
    else:
        company, cik, accession = stem, "", ""

    date_match = _FILING_DATE_RE.search(stem)
    if date_match:
        filing_period = date_match.group(1)
    else:
        acc_yr = _ACCESSION_YEAR_RE.search(accession or stem)
        filing_period = acc_yr.group(1) if acc_yr else ""
    return company, cik, accession, filing_period


def _index_corpus_files(corpus_dir: Path) -> dict[str, Path]:
    """Index raw ``*.txt`` filings in ``corpus_dir`` by multiple lookup keys."""
    index: dict[str, Path] = {}
    if not corpus_dir.is_dir():
        return index

    cik_counts: dict[str, int] = defaultdict(int)
    for txt_path in sorted(corpus_dir.rglob("*.txt")):
        index[txt_path.name] = txt_path
        index[txt_path.stem] = txt_path
        company, cik, accession, _ = _parse_filing_filename(txt_path.stem)
        if accession:
            index[f"acc:{accession}"] = txt_path
        if cik:
            norm_cik = cik.lstrip("0") or "0"
            cik_counts[norm_cik] += 1
            index.setdefault(f"cik:{norm_cik}", txt_path)
            if company:
                index.setdefault(f"co_cik:{company.lower()}:{norm_cik}", txt_path)

    multi_year_ciks = sum(1 for count in cik_counts.values() if count > 1)
    if multi_year_ciks:
        LOGGER.info(
            "Indexed multi-filing corpus (%d CIKs with >1 filing); accession/filename keys take precedence.",
            multi_year_ciks,
        )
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
    import_json: Path,
    corpus_dir: Path,
    limit: Optional[int] = None,
    *,
    force_corpus_dir: bool = False,
) -> tuple[list[dict[str, Any]], str]:
    """Load filing tasks from Label Studio JSON or raw corpus text files.

    Returns:
        A tuple ``(tasks, source_description)`` where each task contains
        ``id`` and ``data`` (with ``data['text']`` guaranteed to be a string).
    """
    resolved_json = (
        None if force_corpus_dir else _resolve_import_json_path(import_json, corpus_dir)
    )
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

    # Fallback (or explicit --from-corpus-dir): build tasks directly from --corpus-dir
    if not corpus_dir.is_dir():
        raise FileNotFoundError(
            f"Neither import JSON ({import_json} / {FALLBACK_IMPORT_JSON}) "
            f"nor corpus directory ({corpus_dir}) could be found."
        )

    txt_files = sorted(corpus_dir.rglob("*.txt"))
    if not txt_files:
        raise FileNotFoundError(
            f"No import JSON found and no '*.txt' filings present in {corpus_dir}."
        )

    if limit is not None:
        txt_files = txt_files[:limit]

    LOGGER.info(
        "Constructing tasks directly from %d '*.txt' filings in %s",
        len(txt_files),
        corpus_dir,
    )

    for idx, txt_path in enumerate(txt_files, start=1):
        company, cik, accession, filing_period = _parse_filing_filename(txt_path.stem)
        tasks.append(
            {
                "id": idx,
                "data": {
                    "company_name": company,
                    "cik": cik,
                    "accession": accession,
                    "filing_period": filing_period,
                    "filename": txt_path.name,
                    "text": _read_text_file(txt_path),
                },
            }
        )

    return tasks, f"{corpus_dir} (*.txt)"


# ---------------------------------------------------------------------------
# Lean Multiprocessing Worker Context (No Raw Text Returned Over IPC)
# ---------------------------------------------------------------------------

_WORKER_SENTENCE_RULES: list[CompiledRule] = []
_WORKER_PARAGRAPH_RULES: list[CompiledRule] = []
_WORKER_MAX_GAP: int = DEFAULT_MAX_GAP


def _init_worker(rule_specs: Sequence[RuleSpec], max_gap: int) -> None:
    """Compile CoGRES rules once per worker process."""
    global _WORKER_SENTENCE_RULES, _WORKER_PARAGRAPH_RULES, _WORKER_MAX_GAP
    _WORKER_SENTENCE_RULES, _WORKER_PARAGRAPH_RULES = compile_rules(rule_specs)
    _WORKER_MAX_GAP = max_gap


def _process_task_worker(
    work_item: tuple[Any, str],
) -> tuple[
    Any,
    list[dict[str, Any]],
    dict[str, CategoryMetrics],
    dict[str, RuleMetrics],
    tuple[int, int, int, int, float],
]:
    """Worker entrypoint: receives only (task_id, raw_text) and returns spans + telemetry."""
    task_id, raw_text = work_item
    result_items, cat_metrics, rule_metrics, doc_stats = match_filing_text(
        task_id=task_id,
        raw_text=raw_text,
        sentence_rules=_WORKER_SENTENCE_RULES,
        paragraph_rules=_WORKER_PARAGRAPH_RULES,
        max_gap=_WORKER_MAX_GAP,
    )
    return task_id, result_items, cat_metrics, rule_metrics, doc_stats


def _build_output_task_data(task_data: dict[str, Any], *, omit_text: bool) -> dict[str, Any]:
    """Optionally strip full 10-K text from output records to prevent Stage 4 JSON bloat."""
    if not omit_text:
        return task_data
    return {k: v for k, v in task_data.items() if k != "text"}


def run_matching_pipeline(
    tasks: Sequence[dict[str, Any]],
    rule_specs: Sequence[RuleSpec],
    workers: int,
    max_gap: int,
    *,
    omit_text: bool = False,
) -> tuple[
    list[dict[str, Any]],
    dict[str, CategoryMetrics],
    dict[str, RuleMetrics],
    list[DocRuntimeRecord],
    float,
]:
    """Run CoGRES matching across all tasks, preserving input order.

    Returns:
        ``(predictions, aggregate_cat_metrics, aggregate_rule_metrics, doc_records, matching_wall_sec)``.
    """
    predictions: list[dict[str, Any]] = []
    aggregate_cat_metrics: dict[str, CategoryMetrics] = defaultdict(CategoryMetrics)
    aggregate_rule_metrics: dict[str, RuleMetrics] = {
        spec.rule_id: RuleMetrics(
            rule_id=spec.rule_id,
            category=spec.category,
            expansion_mode=spec.expansion_mode,
        )
        for spec in rule_specs
    }
    doc_records: list[DocRuntimeRecord] = []

    match_t0 = time.perf_counter()
    if not tasks:
        return predictions, {}, aggregate_rule_metrics, doc_records, 0.0

    effective_workers = max(1, min(workers, len(tasks)))

    def _record_result(
        task: dict[str, Any],
        result_items: list[dict[str, Any]],
        task_cat_metrics: dict[str, CategoryMetrics],
        task_rule_metrics: dict[str, RuleMetrics],
        doc_stats: tuple[int, int, int, int, float],
    ) -> None:
        utf8_bytes, char_count, para_count, sent_count, doc_elapsed = doc_stats
        task_data = task["data"]
        predictions.append(
            {
                "id": task["id"],
                "data": _build_output_task_data(task_data, omit_text=omit_text),
                "predictions": [
                    {
                        "model_version": MODEL_VERSION,
                        "result": result_items,
                    }
                ],
            }
        )
        for cat, cat_m in task_cat_metrics.items():
            aggregate_cat_metrics[cat].merge(cat_m)
        for rid, r_m in task_rule_metrics.items():
            aggregate_rule_metrics[rid].merge(r_m)
        doc_records.append(
            DocRuntimeRecord(
                task_id=task["id"],
                company_name=str(task_data.get("company_name") or task_data.get("company") or ""),
                accession=str(task_data.get("accession") or task_data.get("accession_number") or ""),
                utf8_bytes=utf8_bytes,
                char_count=char_count,
                paragraph_count=para_count,
                sentence_count=sent_count,
                retained_spans=len(result_items),
                elapsed_sec=doc_elapsed,
            )
        )

    if effective_workers == 1:
        sentence_rules, paragraph_rules = compile_rules(rule_specs)
        for task in tasks:
            result_items, task_cat_metrics, task_rule_metrics, doc_stats = match_filing_text(
                task_id=task["id"],
                raw_text=task["data"].get("text", ""),
                sentence_rules=sentence_rules,
                paragraph_rules=paragraph_rules,
                max_gap=max_gap,
            )
            _record_result(task, result_items, task_cat_metrics, task_rule_metrics, doc_stats)
    else:
        work_items = [(task["id"], task["data"].get("text", "")) for task in tasks]
        with ProcessPoolExecutor(
            max_workers=effective_workers,
            initializer=_init_worker,
            initargs=(rule_specs, max_gap),
        ) as executor:
            for task, (_, result_items, task_cat_metrics, task_rule_metrics, doc_stats) in zip(
                tasks, executor.map(_process_task_worker, work_items)
            ):
                _record_result(task, result_items, task_cat_metrics, task_rule_metrics, doc_stats)

    matching_wall_sec = time.perf_counter() - match_t0
    return (
        predictions,
        dict(aggregate_cat_metrics),
        aggregate_rule_metrics,
        doc_records,
        matching_wall_sec,
    )


# ---------------------------------------------------------------------------
# Benchmark Telemetry & Diagnostics Formatting
# ---------------------------------------------------------------------------


def _ordered_categories(
    rule_specs: Sequence[RuleSpec], metrics: dict[str, CategoryMetrics]
) -> list[str]:
    """Return canonical categories first, followed by any additional categories."""
    present = {spec.category for spec in rule_specs} | set(metrics.keys())
    ordered = [cat for cat in CANONICAL_CATEGORIES if cat in present]
    extras = sorted(cat for cat in present if cat not in CANONICAL_CATEGORIES)
    return ordered + extras


def _percentile(sorted_vals: Sequence[float], pct: float) -> float:
    """Compute a linear-interpolated percentile from a sorted non-empty sequence."""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return float(sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac)


def _format_hms(seconds: float) -> str:
    """Format duration in seconds as ``HHh MMm SS.SSs``."""
    whole = int(seconds)
    frac = seconds - whole
    hrs, rem = divmod(whole, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs:02d}h {mins:02d}m {secs + frac:05.2f}s"


def build_telemetry_payload(
    *,
    rulebook_path: Path,
    input_source: str,
    output_path: Path,
    rule_specs: Sequence[RuleSpec],
    cat_metrics: dict[str, CategoryMetrics],
    rule_metrics: dict[str, RuleMetrics],
    doc_records: Sequence[DocRuntimeRecord],
    workers_requested: int,
    max_gap: int,
    omit_text: bool,
    compact_json: bool,
    rule_load_compile_sec: float,
    task_load_sec: float,
    matching_wall_sec: float,
    serialization_sec: float,
    total_wall_sec: float,
) -> dict[str, Any]:
    """Assemble structured runtime, throughput, category, and per-rule telemetry."""
    filings_processed = len(doc_records)
    filings_with_matches = sum(1 for d in doc_records if d.retained_spans > 0)
    filings_zero_matches = filings_processed - filings_with_matches

    total_utf8_bytes = sum(d.utf8_bytes for d in doc_records)
    total_mb = total_utf8_bytes / (1024.0 * 1024.0)
    total_paragraphs = sum(d.paragraph_count for d in doc_records)
    total_sentences = sum(d.sentence_count for d in doc_records)
    total_retained = sum(d.retained_spans for d in doc_records)

    doc_times = sorted(d.elapsed_sec for d in doc_records)
    matching_cpu_sum_sec = sum(doc_times)
    parallel_speedup = (
        matching_cpu_sum_sec / matching_wall_sec if matching_wall_sec > 0 else 0.0
    )

    avg_wall_per_filing_sec = (
        matching_wall_sec / filings_processed if filings_processed > 0 else 0.0
    )
    avg_total_per_filing_sec = (
        total_wall_sec / filings_processed if filings_processed > 0 else 0.0
    )
    avg_cpu_per_filing_sec = (
        matching_cpu_sum_sec / filings_processed if filings_processed > 0 else 0.0
    )

    filings_per_sec_match = (
        filings_processed / matching_wall_sec if matching_wall_sec > 0 else 0.0
    )
    filings_per_min_match = filings_per_sec_match * 60.0
    mb_per_sec_match = total_mb / matching_wall_sec if matching_wall_sec > 0 else 0.0
    sentences_per_sec = (
        total_sentences / matching_wall_sec if matching_wall_sec > 0 else 0.0
    )

    projected_full_match_sec = avg_wall_per_filing_sec * FULL_CORPUS_FILING_COUNT
    projected_full_total_sec = avg_total_per_filing_sec * FULL_CORPUS_FILING_COUNT

    speedup_vs_llm: dict[str, dict[str, float]] = {}
    for bench_name, llm_sec_per_filing in LLM_BENCHMARK_SEC_PER_FILING.items():
        speedup_vs_llm[bench_name] = {
            "llm_sec_per_filing": llm_sec_per_filing,
            "regex_match_sec_per_filing": round(avg_wall_per_filing_sec, 6),
            "regex_end_to_end_sec_per_filing": round(avg_total_per_filing_sec, 6),
            "speedup_matching_only_x": round(
                llm_sec_per_filing / avg_wall_per_filing_sec, 1
            )
            if avg_wall_per_filing_sec > 0
            else 0.0,
            "speedup_end_to_end_x": round(
                llm_sec_per_filing / avg_total_per_filing_sec, 1
            )
            if avg_total_per_filing_sec > 0
            else 0.0,
        }

    categories_ordered = _ordered_categories(rule_specs, cat_metrics)
    per_category_summary: dict[str, dict[str, Any]] = {}
    for cat in categories_ordered:
        cm = cat_metrics.get(cat, CategoryMetrics())
        veto_pct = (cm.vetoed / cm.triggered * 100.0) if cm.triggered > 0 else 0.0
        per_category_summary[cat] = {
            "triggered": cm.triggered,
            "vetoed": cm.vetoed,
            "veto_eff_pct": round(veto_pct, 2),
            "non_vetoed_candidates": cm.non_vetoed_candidates,
            "retained_spans": cm.retained,
            "active_filings": cm.active_filings,
        }

    per_rule_summary: list[dict[str, Any]] = []
    for spec in rule_specs:
        rm = rule_metrics[spec.rule_id]
        veto_pct = (rm.vetoed / rm.triggered * 100.0) if rm.triggered > 0 else 0.0
        per_rule_summary.append(
            {
                "rule_id": rm.rule_id,
                "category": rm.category,
                "expansion_mode": rm.expansion_mode,
                "triggered": rm.triggered,
                "vetoed": rm.vetoed,
                "veto_eff_pct": round(veto_pct, 2),
                "retained_contributions": rm.retained_contributions,
                "active_filings": rm.active_filings,
                "cumulative_cpu_sec": round(rm.elapsed_sec, 6),
                "avg_ms_per_filing": round(
                    (rm.elapsed_sec / filings_processed) * 1000.0, 4
                )
                if filings_processed > 0
                else 0.0,
            }
        )

    slowest_filings = [
        {
            "task_id": d.task_id,
            "company_name": d.company_name,
            "accession": d.accession,
            "utf8_bytes": d.utf8_bytes,
            "sentences": d.sentence_count,
            "retained_spans": d.retained_spans,
            "elapsed_sec": round(d.elapsed_sec, 6),
        }
        for d in sorted(doc_records, key=lambda rec: rec.elapsed_sec, reverse=True)[:5]
    ]

    slowest_rules = sorted(
        per_rule_summary, key=lambda item: item["cumulative_cpu_sec"], reverse=True
    )[:5]

    return {
        "metadata": {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "model_version": MODEL_VERSION,
            "rulebook_path": str(rulebook_path),
            "rule_count": len(rule_specs),
            "sentence_rule_count": sum(1 for r in rule_specs if r.expansion_mode == "sentence"),
            "paragraph_rule_count": sum(1 for r in rule_specs if r.expansion_mode == "paragraph"),
            "input_source": input_source,
            "output_json": str(output_path),
            "dedup_mode": "overlap_only_uncoalesced" if max_gap < 0 else f"coalesce_gap_{max_gap}",
            "max_gap": max_gap,
            "omit_text": omit_text,
            "compact_json": compact_json,
            "full_corpus_filing_count": FULL_CORPUS_FILING_COUNT,
            "environment": {
                "hostname": socket.gethostname(),
                "platform": platform.platform(),
                "processor": platform.processor(),
                "python_version": platform.python_version(),
                "cpu_count_logical": os.cpu_count(),
                "workers_requested": workers_requested,
                "workers_effective": max(1, min(workers_requested, filings_processed or 1)),
            },
        },
        "corpus_stats": {
            "filings_processed": filings_processed,
            "filings_with_matches": filings_with_matches,
            "filings_zero_matches": filings_zero_matches,
            "total_utf8_bytes": total_utf8_bytes,
            "total_megabytes": round(total_mb, 3),
            "total_paragraphs": total_paragraphs,
            "total_sentences": total_sentences,
            "total_retained_spans": total_retained,
        },
        "timing_breakdown_sec": {
            "rule_load_compile_sec": round(rule_load_compile_sec, 6),
            "task_load_sec": round(task_load_sec, 6),
            "matching_wall_sec": round(matching_wall_sec, 6),
            "matching_cpu_sum_sec": round(matching_cpu_sum_sec, 6),
            "serialization_sec": round(serialization_sec, 6),
            "total_wall_sec": round(total_wall_sec, 6),
            "parallel_speedup_x": round(parallel_speedup, 2),
        },
        "throughput_and_latency": {
            "avg_wall_sec_per_filing_matching": round(avg_wall_per_filing_sec, 6),
            "avg_wall_ms_per_filing_matching": round(avg_wall_per_filing_sec * 1000.0, 3),
            "avg_wall_sec_per_filing_end_to_end": round(avg_total_per_filing_sec, 6),
            "avg_cpu_sec_per_filing": round(avg_cpu_per_filing_sec, 6),
            "median_doc_sec": round(statistics.median(doc_times), 6) if doc_times else 0.0,
            "p95_doc_sec": round(_percentile(doc_times, 95.0), 6),
            "max_doc_sec": round(doc_times[-1], 6) if doc_times else 0.0,
            "filings_per_sec_matching": round(filings_per_sec_match, 3),
            "filings_per_min_matching": round(filings_per_min_match, 1),
            "utf8_mb_per_sec_matching": round(mb_per_sec_match, 3),
            "sentences_per_sec_matching": round(sentences_per_sec, 1),
            f"projected_{FULL_CORPUS_FILING_COUNT}_filings_matching_sec": round(
                projected_full_match_sec, 2
            ),
            f"projected_{FULL_CORPUS_FILING_COUNT}_filings_matching_hms": _format_hms(
                projected_full_match_sec
            ),
            f"projected_{FULL_CORPUS_FILING_COUNT}_filings_end_to_end_sec": round(
                projected_full_total_sec, 2
            ),
            f"projected_{FULL_CORPUS_FILING_COUNT}_filings_end_to_end_hms": _format_hms(
                projected_full_total_sec
            ),
        },
        "llm_runtime_comparison": speedup_vs_llm,
        "per_category_summary": per_category_summary,
        "per_rule_summary": per_rule_summary,
        "slowest_filings_top5": slowest_filings,
        "slowest_rules_top5": slowest_rules,
    }


def format_summary_table(
    *,
    telemetry: dict[str, Any],
    telemetry_path: Optional[Path],
) -> str:
    """Build a publication-ready ASCII diagnostic and runtime comparison summary."""
    meta = telemetry["metadata"]
    corpus = telemetry["corpus_stats"]
    timing = telemetry["timing_breakdown_sec"]
    n_full = meta["full_corpus_filing_count"]
    perf = telemetry["throughput_and_latency"]
    llm_cmp = telemetry["llm_runtime_comparison"]
    per_cat = telemetry["per_category_summary"]

    header_cols = (
        f"{'Category':<20} | {'Triggered':>9} | {'Vetoed':>8} | "
        f"{'Veto %':>7} | {'Retained':>9} | {'Docs >=1':>8}"
    )
    divider = "-" * len(header_cols)
    thick_divider = "=" * len(header_cols)

    gap_label = (
        "overlap-only (uncoalesced)"
        if meta["max_gap"] < 0
        else f"coalesce_gap={meta['max_gap']}"
    )

    lines = [
        thick_divider,
        "STAGE 3/4 CoGRES MATCHING & RUNTIME BENCHMARK SUMMARY",
        thick_divider,
        f"Model Version     : {meta['model_version']}",
        f"Rulebook          : {meta['rulebook_path']} ({meta['rule_count']} rules: "
        f"{meta['sentence_rule_count']} sentence, {meta['paragraph_rule_count']} paragraph)",
        f"Input Source      : {meta['input_source']}",
        f"Output JSON       : {meta['output_json']} (omit_text={meta['omit_text']})",
        f"Telemetry JSON    : {telemetry_path if telemetry_path else 'disabled'}",
        f"Filings Processed : {corpus['filings_processed']} "
        f"({corpus['filings_with_matches']} active / {corpus['filings_zero_matches']} zero) | "
        f"workers={meta['environment']['workers_effective']} | dedup={gap_label}",
        f"Corpus Volume     : {corpus['total_megabytes']:.2f} MB UTF-8 | "
        f"{corpus['total_paragraphs']:,d} paragraphs | {corpus['total_sentences']:,d} sentences",
        divider,
        header_cols,
        divider,
    ]

    total_triggered = 0
    total_vetoed = 0
    total_retained = 0

    for category, stats in per_cat.items():
        total_triggered += stats["triggered"]
        total_vetoed += stats["vetoed"]
        total_retained += stats["retained_spans"]
        lines.append(
            f"{category:<20} | {stats['triggered']:>9,d} | {stats['vetoed']:>8,d} | "
            f"{stats['veto_eff_pct']:>6.2f}% | {stats['retained_spans']:>9,d} | "
            f"{stats['active_filings']:>8,d}"
        )

    total_veto_pct = (
        (total_vetoed / total_triggered * 100.0) if total_triggered > 0 else 0.0
    )
    lines.extend(
        [
            divider,
            f"{'TOTAL':<20} | {total_triggered:>9,d} | {total_vetoed:>8,d} | "
            f"{total_veto_pct:>6.2f}% | {total_retained:>9,d} | "
            f"{corpus['filings_with_matches']:>8,d}",
            thick_divider,
            "RUNTIME & THROUGHPUT METRICS (CPU DETERMINISTIC ENGINE)",
            divider,
            f"Rule Load+Compile : {timing['rule_load_compile_sec']:.4f}s",
            f"Task/Text Load    : {timing['task_load_sec']:.4f}s",
            f"Matching (Wall)   : {timing['matching_wall_sec']:.4f}s "
            f"(CPU sum={timing['matching_cpu_sum_sec']:.4f}s, "
            f"parallel={timing['parallel_speedup_x']:.2f}x)",
            f"JSON Serialize    : {timing['serialization_sec']:.4f}s",
            f"End-to-End Wall   : {timing['total_wall_sec']:.4f}s",
            f"Per-Filing Wall   : {perf['avg_wall_sec_per_filing_matching']:.4f}s "
            f"({perf['avg_wall_ms_per_filing_matching']:.1f} ms) matching | "
            f"{perf['avg_wall_sec_per_filing_end_to_end']:.4f}s end-to-end",
            f"Doc Latency (CPU) : median={perf['median_doc_sec']*1000:.1f} ms | "
            f"p95={perf['p95_doc_sec']*1000:.1f} ms | max={perf['max_doc_sec']*1000:.1f} ms",
            f"Throughput (Match): {perf['filings_per_sec_matching']:.2f} filings/sec "
            f"({perf['filings_per_min_matching']:.1f} filings/min) | "
            f"{perf['utf8_mb_per_sec_matching']:.2f} MB/sec | "
            f"{perf['sentences_per_sec_matching']:,.0f} sent/sec",
            f"Stage 4 Proj {n_full} : {perf[f'projected_{n_full}_filings_matching_hms']} matching | "
            f"{perf[f'projected_{n_full}_filings_end_to_end_hms']} end-to-end",
            divider,
            "SPEEDUP VS. CHAPTER 4 LLM BENCHMARKS (PER-FILING WALL CLOCK)",
            divider,
            f"vs Stage 1 Cloud Gemini (110.4s/doc) : "
            f"{llm_cmp['stage1_cloud_gemini']['speedup_matching_only_x']:,.1f}x matching | "
            f"{llm_cmp['stage1_cloud_gemini']['speedup_end_to_end_x']:,.1f}x end-to-end",
            f"vs Stage 2 R2 It.3 Qwen  (45.6s/doc) : "
            f"{llm_cmp['stage2_r2_iter3_qwen_rtx4060']['speedup_matching_only_x']:,.1f}x matching | "
            f"{llm_cmp['stage2_r2_iter3_qwen_rtx4060']['speedup_end_to_end_x']:,.1f}x end-to-end",
            f"vs Stage 2 R3 It.2 Qwen  (39.2s/doc) : "
            f"{llm_cmp['stage2_r3_iter2_qwen_rtx4060']['speedup_matching_only_x']:,.1f}x matching | "
            f"{llm_cmp['stage2_r3_iter2_qwen_rtx4060']['speedup_end_to_end_x']:,.1f}x end-to-end",
            thick_divider,
        ]
    )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    """Parse command-line interface arguments."""
    parser = argparse.ArgumentParser(
        description=(
            "Execute Stage 3/4 CoGRES rulebook matching against SEC Form 10-K "
            "filings, write Label Studio-compatible predictions JSON, and emit "
            "per-rule and LLM-comparable runtime telemetry."
        )
    )
    parser.add_argument(
        "--rulebook",
        type=Path,
        default=Path(DEFAULT_RULEBOOK),
        help=f"Path to synthesized CoGRES rulebook JSON (default: {DEFAULT_RULEBOOK}).",
    )
    parser.add_argument(
        "--corpus-dir",
        type=Path,
        default=Path(DEFAULT_CORPUS_DIR),
        help=f"Path to raw 10-K text filings directory (default: {DEFAULT_CORPUS_DIR}).",
    )
    parser.add_argument(
        "--import-json",
        type=Path,
        default=Path(DEFAULT_IMPORT_JSON),
        help=(
            f"Path to Label Studio tasks JSON (default: {DEFAULT_IMPORT_JSON}; "
            f"falls back to {FALLBACK_IMPORT_JSON} if absent)."
        ),
    )
    parser.add_argument(
        "--from-corpus-dir",
        action="store_true",
        help="Ignore --import-json and scan all '*.txt' filings under --corpus-dir (ideal for Stage 4).",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path(DEFAULT_OUTPUT_JSON),
        help=f"Path to write Label Studio predictions JSON (default: {DEFAULT_OUTPUT_JSON}).",
    )
    parser.add_argument(
        "--telemetry-json",
        type=Path,
        default=None,
        help=(
            "Path to write detailed runtime, per-category, and per-rule telemetry JSON "
            "(default: <output-json-stem>_telemetry.json; pass 'none' to disable)."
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
            "Span merge gap in characters. Default -1 performs strict overlap-only "
            "deduplication (uncoalesced for apples-to-apples Bidirectional scoring in "
            "evaluate_pipeline_rounds.py). Set >=0 (e.g., 15) to pre-coalesce."
        ),
    )
    parser.add_argument(
        "--omit-text",
        action="store_true",
        help=(
            "Omit full filing 'text' from output prediction records (recommended for "
            "Stage 4 2,478-filing runs and evaluate_pipeline_rounds.py scoring)."
        ),
    )
    parser.add_argument(
        "--compact-json",
        action="store_true",
        help="Write minified JSON without indentation to reduce Stage 4 disk I/O.",
    )
    parser.add_argument(
        "--allow-custom-categories",
        action="store_true",
        help="Disable strict validation against the 6 canonical climate taxonomy categories.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional integer limit on number of filings to process for quick testing.",
    )
    return parser.parse_args(argv)


def _resolve_telemetry_path(
    output_json: Path, telemetry_arg: Optional[Path]
) -> Optional[Path]:
    """Determine telemetry JSON path (auto-derived unless disabled with 'none')."""
    if telemetry_arg is not None:
        if str(telemetry_arg).strip().lower() in {"none", "off", "false", ""}:
            return None
        return telemetry_arg
    return output_json.with_name(f"{output_json.stem}_telemetry.json")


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
    if args.max_gap < -1:
        LOGGER.error("--max-gap must be >= -1 (received %d).", args.max_gap)
        return 2
    if args.limit is not None and args.limit < 0:
        LOGGER.error("--limit must be >= 0 (received %d).", args.limit)
        return 2

    total_t0 = time.perf_counter()

    # 1. Load & validate rulebook (fail fast before spawning workers)
    rule_t0 = time.perf_counter()
    rule_specs = load_rulebook(
        args.rulebook, allow_custom_categories=args.allow_custom_categories
    )
    compile_rules(rule_specs)
    rule_load_compile_sec = time.perf_counter() - rule_t0
    LOGGER.info(
        "Validated and compiled %d CoGRES rules from %s in %.4fs",
        len(rule_specs),
        args.rulebook,
        rule_load_compile_sec,
    )

    # 2. Load tasks and filing texts
    load_t0 = time.perf_counter()
    tasks, input_source = load_tasks(
        import_json=args.import_json,
        corpus_dir=args.corpus_dir,
        limit=args.limit,
        force_corpus_dir=args.from_corpus_dir,
    )
    task_load_sec = time.perf_counter() - load_t0
    LOGGER.info(
        "Loaded %d filing task(s) from %s in %.4fs",
        len(tasks),
        input_source,
        task_load_sec,
    )

    # 3. Execute parallel CoGRES matching & deduplication
    (
        predictions,
        aggregate_cat_metrics,
        aggregate_rule_metrics,
        doc_records,
        matching_wall_sec,
    ) = run_matching_pipeline(
        tasks=tasks,
        rule_specs=rule_specs,
        workers=args.workers,
        max_gap=args.max_gap,
        omit_text=args.omit_text,
    )

    # 4. Write Label Studio predictions JSON
    ser_t0 = time.perf_counter()
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    with args.output_json.open("w", encoding="utf-8") as handle:
        if args.compact_json:
            json.dump(predictions, handle, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(predictions, handle, ensure_ascii=False, indent=2)
    serialization_sec = time.perf_counter() - ser_t0

    total_wall_sec = time.perf_counter() - total_t0

    # 5. Build & persist benchmark telemetry JSON
    telemetry_path = _resolve_telemetry_path(args.output_json, args.telemetry_json)
    telemetry = build_telemetry_payload(
        rulebook_path=args.rulebook,
        input_source=input_source,
        output_path=args.output_json,
        rule_specs=rule_specs,
        cat_metrics=aggregate_cat_metrics,
        rule_metrics=aggregate_rule_metrics,
        doc_records=doc_records,
        workers_requested=args.workers,
        max_gap=args.max_gap,
        omit_text=args.omit_text,
        compact_json=args.compact_json,
        rule_load_compile_sec=rule_load_compile_sec,
        task_load_sec=task_load_sec,
        matching_wall_sec=matching_wall_sec,
        serialization_sec=serialization_sec,
        total_wall_sec=total_wall_sec,
    )
    if telemetry_path is not None:
        telemetry_path.parent.mkdir(parents=True, exist_ok=True)
        with telemetry_path.open("w", encoding="utf-8") as handle:
            json.dump(telemetry, handle, ensure_ascii=False, indent=2)

    # 6. Print summary diagnostics & LLM runtime comparison table
    print(format_summary_table(telemetry=telemetry, telemetry_path=telemetry_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())