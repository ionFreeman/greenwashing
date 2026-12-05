"""Stage 3: Counterexample-Guided Regular Expression Synthesis (CoGRES) Rulebook Composer.

Prepares context-wrapped training packets (verified positive seed spans + recurring
false-positive counterexamples from Stage 2 diagnostics) and prompts the Gemini API
via the `google-genai` SDK using Structured Outputs to synthesize modular, single-purpose
Python regular expression labeling functions (LFs) across all six taxonomy categories:
  - Decarbonization
  - Transition Risk
  - Physical Risk
  - Green Financing
  - Governance
  - Regulatory Risk

HARD BOUNDARIES:
  - Does NOT author regular expressions directly.
  - Does NOT execute regular expressions against full filings or scoring harnesses.
  - Runs static syntax, ReDoS, and boundary-polarity linter checks plus an in-memory
    smoke test strictly against each category's sampled training packet (no full
    corpus matching; disable with --skip-smoke-test).
  - Preserves existing categories in `--output-json` when running a `--categories`
    subset (pass `--overwrite` to start fresh) and checkpoints after every category
    so an API error or quota exhaustion never wipes completed categories.
  - Enforces dry-run capability to inspect prompt payloads, character counts, and
    token budgets before any live API execution.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

# Base project directories
BASE_PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SEED_FILE = BASE_PROJECT_DIR / "seed_set" / "greenwashing-humanannotated-integrated.json"
DEFAULT_CORPUS_DIR = BASE_PROJECT_DIR / "seed_set"
DEFAULT_OUTPUT_JSON = BASE_PROJECT_DIR / "rulebooks" / "stage3_cogres_rulebook_draft.json"
DEFAULT_OUTPUT_MD = BASE_PROJECT_DIR / "rulebooks" / "stage3_cogres_rulebook_review.md"

# Auto-detect latest Stage 2 diagnostics file
DEFAULT_DIAG_CANDIDATES = [
    BASE_PROJECT_DIR / "round3_convergence_run" / "eval" / "qwen_round3_iter_2_prompt_upgrade_diagnostics.json",
    BASE_PROJECT_DIR / "qwen_round3_coalesced_prompt_upgrade_diagnostics.json",
    BASE_PROJECT_DIR / "round2_convergence_run" / "eval" / "qwen_round2_iter_3_prompt_upgrade_diagnostics.json",
]
DEFAULT_DIAG_FILE = next((p for p in DEFAULT_DIAG_CANDIDATES if p.exists()), None)

TAXONOMY_CATEGORIES = [
    "Decarbonization",
    "Transition Risk",
    "Physical Risk",
    "Green Financing",
    "Governance",
    "Regulatory Risk",
]

# Precompiled static linter regexes
_UNBOUNDED_GAP_RE = re.compile(r"(?<!\\)\.[*+][?]?(?!\s*\\d|\{[0-9]+,[0-9]+\})")
_NESTED_QUANTIFIER_RE = re.compile(
    r"\((?:[^()]*?(?:\.\*|\.\+|[a-zA-Z0-9_]\+|\\[wsd]\+))\)\s*(?:\+|\*|\{\d+,\})"
)
_NESTED_WILDCARD_RE = re.compile(r"\([^)]*?\.[*+][^)]*?\)\s*(?:\+|\*|\{\d+,\})")

# Catches inverted-polarity bounded gaps like (?:\W+\w+){0,12}\bword or (?:\s+\S+){0,15}\bword
# where the repeating group ends on a word/non-space character immediately before a word boundary
# or word-initial token (mathematically unmatchable in Python re).
_INVERTED_WORD_GAP_RE = re.compile(
    r"\((?:\?:)?\\W\+\\w\+\)\{\d+,\d+\}(?!\\W|\\s)"
)
_INVERTED_SPACE_GAP_RE = re.compile(
    r"\((?:\?:)?\\s\+\\S\+\)\{\d+,\d+\}(?!\\s|\\W)"
)


# ---------------------------------------------------------------------------
# Structured Output Schema for Gemini API (CoGRES Rulebook Synthesis)
# ---------------------------------------------------------------------------
class LabelingFunctionRule(BaseModel):
    rule_id: str = Field(
        description=(
            "Unique rule identifier adhering to prefix convention, e.g. "
            "DC_01_emissions_netzero, TR_02_stranded_assets, PR_01_acute_weather, "
            "GF_01_tax_equity_vie, GV_01_board_climate_charter, RR_01_sec_climate_disclosure"
        )
    )
    category: str = Field(
        description=(
            "Exact taxonomy category name: Decarbonization, Transition Risk, "
            "Physical Risk, Green Financing, Governance, or Regulatory Risk"
        )
    )
    description: str = Field(
        description=(
            "Concise academic explanation of the specific thematic claim or "
            "disclosure mechanism targeted by this labeling function"
        )
    )
    anchor_lexicon: list[str] = Field(
        description=(
            "List of primary domain keywords, stems, or technical synonyms "
            "represented in the pattern anchor"
        )
    )
    pattern: str = Field(
        description=(
            "Case-insensitive Python regular expression combining semantic anchor lexicon, "
            r"bounded word-proximity gaps using trailing-separator polarity (e.g. \W+(?:\w+\W+){0,25} "
            r"or \s+(?:\S+\s+){0,20}), and qualifying predicates. NEVER use unbounded .* or .+ "
            r"wildcards, and NEVER use inverted-polarity gaps like (?:\W+\w+){0,25} before \b or a word"
        )
    )
    negative_patterns: list[str] = Field(
        default_factory=list,
        description=(
            "List of regexes that veto a match in the same sentence or paragraph to block "
            "homographs and recurring Stage 2 False Positive distractors. Use trailing-separator "
            r"proximity gaps such as \W+(?:\w+\W+){0,12} whenever proximity matching is needed"
        ),
    )
    expansion_mode: Literal["sentence", "paragraph"] = Field(
        description=(
            "'sentence' for discrete quantitative targets or commitments; "
            "'paragraph' for cohesive disclosure sections or narrative descriptions"
        )
    )
    rationale: str = Field(
        description=(
            "Brief technical explanation of which verified positive seed spans motivated "
            "this rule and which Stage 2 False Positive distractors it actively vetoes"
        )
    )


class CategoryRulebook(BaseModel):
    category: str = Field(description="Taxonomy category for this rulebook partition")
    rules: list[LabelingFunctionRule] = Field(
        description="List of 4 to 8 modular, single-purpose Python regular expression labeling functions"
    )


# ---------------------------------------------------------------------------
# Static Safety, ReDoS, & Boundary-Polarity Linter (No Corpus Execution)
# ---------------------------------------------------------------------------
def lint_regular_expression(pattern_str: str) -> dict[str, Any]:
    """
    Statically checks a regular expression string without executing it over corpus text.

    Verifies:
      1. Python `re.compile(..., re.IGNORECASE)` syntax validity.
      2. Common catastrophic backtracking (ReDoS) hazards (unbounded wildcards,
         unbounded nested quantifiers).
      3. Inverted-polarity proximity gaps such as `(?:\\W+\\w+){0,N}` or `(?:\\s+\\S+){0,N}`
         not followed by a separator, which land on a word character and become
         mathematically unmatchable before `\\b` or a subsequent word token.
    """
    # 1. Compilation check
    try:
        re.compile(pattern_str, re.IGNORECASE)
    except re.error as exc:
        return {
            "valid": False,
            "compile_error": str(exc),
            "redos_warning": False,
            "redos_warning_msg": None,
            "polarity_warning": False,
            "polarity_warning_msg": None,
        }

    # 2. Static ReDoS checks
    redos_warning = False
    warning_msgs: list[str] = []

    m_gap = _UNBOUNDED_GAP_RE.search(pattern_str)
    if m_gap:
        redos_warning = True
        warning_msgs.append(
            f"Unbounded wildcard ('{m_gap.group(0)}') detected across gap. "
            r"Use bounded proximity with trailing separator, e.g. \W+(?:\w+\W+){0,25}."
        )

    for m in _NESTED_QUANTIFIER_RE.finditer(pattern_str):
        matched_str = m.group(0)
        # Exclude standard delimiter-separated numbers like (?:[,\.]\d+)*
        if re.search(r"\[[^\]]+\]\s*\\d\+\)\s*\*$", matched_str):
            continue
        redos_warning = True
        warning_msgs.append(f"Nested unbounded quantifier detected: '{matched_str}'.")

    m_nwild = _NESTED_WILDCARD_RE.search(pattern_str)
    if m_nwild:
        redos_warning = True
        warning_msgs.append(
            f"Unbounded wildcard inside repeating group detected: '{m_nwild.group(0)}'."
        )

    # 3. Boundary-polarity satisfiability check
    polarity_warning = False
    polarity_msgs: list[str] = []

    for m_inv in _INVERTED_WORD_GAP_RE.finditer(pattern_str):
        polarity_warning = True
        polarity_msgs.append(
            f"Inverted-polarity word gap '{m_inv.group(0)}' ends on \\w+ with no trailing "
            r"separator, making adjacent \b or word tokens unmatchable. Use \W+(?:\w+\W+){m,n}."
        )

    for m_inv_s in _INVERTED_SPACE_GAP_RE.finditer(pattern_str):
        polarity_warning = True
        polarity_msgs.append(
            f"Inverted-polarity whitespace gap '{m_inv_s.group(0)}' ends on \\S+ with no "
            r"trailing separator, making adjacent \b or word tokens unmatchable. Use \s+(?:\S+\s+){m,n}."
        )

    return {
        "valid": True,
        "compile_error": None,
        "redos_warning": redos_warning,
        "redos_warning_msg": "; ".join(warning_msgs) if warning_msgs else None,
        "polarity_warning": polarity_warning,
        "polarity_warning_msg": "; ".join(polarity_msgs) if polarity_msgs else None,
    }


def lint_rule_entry(rule: dict[str, Any]) -> dict[str, Any]:
    """Sanitizes accidental edge whitespace and lints pattern + negative_patterns."""
    out = dict(rule)
    cleaned_pattern = str(rule.get("pattern", "")).strip()
    cleaned_negatives = [
        str(p).strip() for p in (rule.get("negative_patterns") or []) if str(p).strip()
    ]
    out["pattern"] = cleaned_pattern
    out["negative_patterns"] = cleaned_negatives

    pat_lint = lint_regular_expression(cleaned_pattern)
    out["compile_error"] = pat_lint["compile_error"]
    out["redos_warning"] = pat_lint["redos_warning"]
    out["redos_warning_msg"] = pat_lint["redos_warning_msg"]
    out["polarity_warning"] = pat_lint["polarity_warning"]
    out["polarity_warning_msg"] = pat_lint["polarity_warning_msg"]

    neg_lints = []
    for neg_pat in cleaned_negatives:
        n_res = lint_regular_expression(neg_pat)
        neg_lints.append(
            {
                "pattern": neg_pat,
                "compile_error": n_res["compile_error"],
                "redos_warning": n_res["redos_warning"],
                "redos_warning_msg": n_res["redos_warning_msg"],
                "polarity_warning": n_res["polarity_warning"],
                "polarity_warning_msg": n_res["polarity_warning_msg"],
            }
        )
    out["negative_patterns_lint"] = neg_lints
    return out


# ---------------------------------------------------------------------------
# In-Memory Training-Packet Smoke Test (No Full-Corpus Execution)
# ---------------------------------------------------------------------------
def smoke_test_rule_on_packet(
    rule: dict[str, Any],
    sampled_positives: list[dict[str, Any]],
    sampled_fps: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Executes a single compiled rule strictly in memory against the sampled positive
    spans and Stage 2 FP distractors already included in that category's prompt packet.

    Catches dead/unsatisfiable rules (0 positive hits), overly aggressive negative
    vetoes that suppress verified positives, and unblocked FP distractors before
    launching full seed-corpus matching.
    """
    pos_total = len(sampled_positives)
    fp_total = len(sampled_fps)

    base_report = {
        "evaluated": False,
        "sample_pos_total": pos_total,
        "sample_pos_triggered": 0,
        "sample_pos_vetoed": 0,
        "sample_pos_retained": 0,
        "sample_fp_total": fp_total,
        "sample_fp_triggered": 0,
        "sample_fp_vetoed": 0,
        "sample_fp_leaked": 0,
        "dead_rule_warning": False,
        "over_veto_warning": False,
    }

    if rule.get("compile_error"):
        return base_report

    try:
        primary_re = re.compile(rule.get("pattern", ""), re.IGNORECASE)
    except re.error:
        return base_report

    neg_res: list[re.Pattern[str]] = []
    for neg_pat in rule.get("negative_patterns", []):
        try:
            neg_res.append(re.compile(neg_pat, re.IGNORECASE))
        except re.error:
            continue

    pos_triggered = 0
    pos_vetoed = 0
    for item in sampled_positives:
        text = item.get("target_span", "")
        if not text:
            continue
        if primary_re.search(text):
            pos_triggered += 1
            if neg_res and any(nr.search(text) for nr in neg_res):
                pos_vetoed += 1

    fp_triggered = 0
    fp_vetoed = 0
    for item in sampled_fps:
        text = item.get("target_span", "")
        if not text:
            continue
        if primary_re.search(text):
            fp_triggered += 1
            if neg_res and any(nr.search(text) for nr in neg_res):
                fp_vetoed += 1

    pos_retained = pos_triggered - pos_vetoed
    fp_leaked = fp_triggered - fp_vetoed

    return {
        "evaluated": True,
        "sample_pos_total": pos_total,
        "sample_pos_triggered": pos_triggered,
        "sample_pos_vetoed": pos_vetoed,
        "sample_pos_retained": pos_retained,
        "sample_fp_total": fp_total,
        "sample_fp_triggered": fp_triggered,
        "sample_fp_vetoed": fp_vetoed,
        "sample_fp_leaked": fp_leaked,
        "dead_rule_warning": (pos_total > 0 and pos_retained == 0),
        "over_veto_warning": (pos_triggered > 0 and pos_vetoed > 0 and pos_vetoed >= pos_retained),
    }


# ---------------------------------------------------------------------------
# Existing Rulebook State & Per-Category Checkpointing
# ---------------------------------------------------------------------------
def load_existing_rulebook_state(
    output_json: Path,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, dict[str, Any]]]:
    """Loads any previously synthesized categories from output_json so partial runs preserve them."""
    if not output_json.is_file():
        return {}, {}
    try:
        existing = json.loads(output_json.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        print(f"[WARN] Could not parse existing {output_json} ({exc}); starting fresh.", flush=True)
        return {}, {}

    if not isinstance(existing, dict):
        return {}, {}

    raw_rb = existing.get("rulebook")
    raw_sum = existing.get("per_category_summary")
    rb_out: dict[str, list[dict[str, Any]]] = {}
    sum_out: dict[str, dict[str, Any]] = {}

    if isinstance(raw_rb, dict):
        for cat, rules in raw_rb.items():
            if isinstance(rules, list) and rules:
                rb_out[cat] = rules
    if isinstance(raw_sum, dict):
        for cat, rec in raw_sum.items():
            if isinstance(rec, dict) and cat in rb_out:
                sum_out[cat] = rec

    return rb_out, sum_out


def aggregate_rulebook_counts(
    rulebook_results: dict[str, list[dict[str, Any]]],
) -> dict[str, int]:
    """Recomputes total rule and linter/smoke counts across all currently persisted categories."""
    total_rules = 0
    total_compile_errors = 0
    total_redos_warnings = 0
    total_polarity_warnings = 0
    total_dead_rule_warnings = 0

    for rules in rulebook_results.values():
        total_rules += len(rules)
        for r in rules:
            if r.get("compile_error"):
                total_compile_errors += 1
            if r.get("redos_warning"):
                total_redos_warnings += 1
            if r.get("polarity_warning"):
                total_polarity_warnings += 1
            if r.get("packet_smoke_test", {}).get("dead_rule_warning"):
                total_dead_rule_warnings += 1
            for neg_lint in r.get("negative_patterns_lint", []):
                if neg_lint.get("compile_error"):
                    total_compile_errors += 1
                if neg_lint.get("redos_warning"):
                    total_redos_warnings += 1
                if neg_lint.get("polarity_warning"):
                    total_polarity_warnings += 1

    return {
        "total_rules": total_rules,
        "total_compile_errors": total_compile_errors,
        "total_redos_warnings": total_redos_warnings,
        "total_polarity_warnings": total_polarity_warnings,
        "total_dead_rule_warnings": total_dead_rule_warnings,
    }


def save_rulebook_checkpoint(
    *,
    output_json: Path,
    output_md: Path,
    rulebook_results: dict[str, list[dict[str, Any]]],
    category_records: dict[str, dict[str, Any]],
    args: argparse.Namespace,
) -> dict[str, Any]:
    """Atomically writes merged JSON and review Markdown across all populated categories."""
    ordered_cats = [c for c in TAXONOMY_CATEGORIES if c in rulebook_results] + [
        c for c in rulebook_results if c not in TAXONOMY_CATEGORIES
    ]
    ordered_rulebook = {c: rulebook_results[c] for c in ordered_cats}
    ordered_summary = {c: category_records.get(c, {}) for c in ordered_cats}

    counts = aggregate_rulebook_counts(ordered_rulebook)
    total_usage = {
        key: sum(
            (rec.get("usage_metadata") or {}).get(key, 0)
            for rec in ordered_summary.values()
        )
        for key in (
            "prompt_token_count",
            "candidates_token_count",
            "total_token_count",
            "thoughts_token_count",
        )
    }

    metadata = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "model": args.model,
        "thinking_level": args.thinking_level,
        "temperature": args.temperature,
        "seed_file": str(args.seed_file),
        "diagnostics_file": str(args.diagnostics_file) if args.diagnostics_file else None,
        "total_rules": counts["total_rules"],
        "total_compile_errors": counts["total_compile_errors"],
        "total_redos_warnings": counts["total_redos_warnings"],
        "total_polarity_warnings": counts["total_polarity_warnings"],
        "total_dead_rule_warnings": counts["total_dead_rule_warnings"],
        "packet_smoke_test_enabled": not args.skip_smoke_test,
        "usage_metadata": total_usage,
        "taxonomy_categories": ordered_cats,
    }

    full_payload = {
        "metadata": metadata,
        "per_category_summary": ordered_summary,
        "rulebook": ordered_rulebook,
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    tmp_json = output_json.with_suffix(output_json.suffix + ".tmp")
    tmp_json.write_text(json.dumps(full_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_json.replace(output_json)

    write_rulebook_markdown_review(output_md, ordered_rulebook, metadata, ordered_cats)
    return metadata


# ---------------------------------------------------------------------------
# Data Loading & Context-Wrapping Engine (Verified Slicing)
# ---------------------------------------------------------------------------
def build_cik_to_filing_map(corpus_dir: Path) -> dict[str, Path]:
    """Maps 10-digit CIK strings and filing stems to filing text files in corpus_dir (using rglob)."""
    filing_map: dict[str, Path] = {}
    if not corpus_dir.exists():
        return filing_map

    for p in corpus_dir.rglob("*.txt"):
        parts = p.stem.split("_")
        for part in parts:
            if part.isdigit() and len(part) == 10:
                filing_map[part] = p
                break
        filing_map[p.stem] = p
    return filing_map


class FilingBufferCache:
    """Caches loaded filing raw bytes, CRLF decoded strings, and normalized universal-newline strings."""

    def __init__(self, cik_map: dict[str, Path]) -> None:
        self.cik_map = cik_map
        self.cache: dict[Path, tuple[bytes, str, bytes, str]] = {}

    def get_filing_buffers(
        self, cik_or_stem: str
    ) -> tuple[bytes | None, str | None, bytes | None, str | None]:
        p = self.cik_map.get(cik_or_stem)
        if not p or not p.exists():
            return None, None, None, None

        if p not in self.cache:
            raw_bytes = p.read_bytes()
            raw_text_crlf = raw_bytes.decode("utf-8", errors="replace")
            raw_text_norm = p.read_text(encoding="utf-8", errors="replace")
            raw_bytes_norm = raw_text_norm.encode("utf-8")
            self.cache[p] = (raw_bytes, raw_text_crlf, raw_bytes_norm, raw_text_norm)

        return self.cache[p]


def resolve_context_wrapped_span(
    stored_text: str,
    start: int | None,
    end: int | None,
    raw_bytes: bytes | None,
    raw_text_crlf: str | None,
    raw_bytes_norm: bytes | None,
    raw_text_norm: str | None,
    task_data_text: str | None = None,
    context_chars: int = 75,
) -> tuple[bool, str, int | None, int | None, str, str]:
    """
    Verifies offset slicing against stored reference text without blindly overwriting target_span.

    Tests in sequence:
      (a) UTF-8 byte slicing (raw_bytes[start:end])
      (b) Character slicing (raw_text[start:end])
      (c) task["data"]["text"] if present as document text
      (d) Exact substring search near start in raw_text (and global search fallback)

    Never overwrites stored_text with unverified slices. Returns:
      (matched, verified_span, resolved_start, resolved_end, leading_context, trailing_context)
    """
    if not stored_text:
        return False, "", start, end, "", ""

    buffer_pairs = [
        (raw_bytes_norm, raw_text_norm),
        (raw_bytes, raw_text_crlf),
    ]

    for b_buf, t_buf in buffer_pairs:
        if b_buf is None or t_buf is None:
            continue

        # (a) UTF-8 byte slicing
        if start is not None and end is not None and 0 <= start <= len(b_buf) and start <= end <= len(b_buf):
            try:
                b_slice = b_buf[start:end].decode("utf-8", errors="replace")
                if b_slice == stored_text:
                    start_char = len(b_buf[:start].decode("utf-8", errors="replace"))
                    end_char = len(b_buf[:end].decode("utf-8", errors="replace"))
                    lead = t_buf[max(0, start_char - context_chars):start_char]
                    trail = t_buf[end_char:min(len(t_buf), end_char + context_chars)]
                    return True, stored_text, start_char, end_char, lead, trail
            except Exception:
                pass

        # (b) Character slicing
        if start is not None and end is not None and 0 <= start <= len(t_buf) and start <= end <= len(t_buf):
            if t_buf[start:end] == stored_text:
                lead = t_buf[max(0, start - context_chars):start]
                trail = t_buf[end:min(len(t_buf), end + context_chars)]
                return True, stored_text, start, end, lead, trail

    # (c) task["data"]["text"] if present as raw document text
    if (
        task_data_text
        and isinstance(task_data_text, str)
        and len(task_data_text) > 500
        and not task_data_text.startswith(("/", "http", "\\"))
    ):
        if start is not None and end is not None and 0 <= start <= len(task_data_text) and start <= end <= len(task_data_text):
            if task_data_text[start:end] == stored_text:
                lead = task_data_text[max(0, start - context_chars):start]
                trail = task_data_text[end:min(len(task_data_text), end + context_chars)]
                return True, stored_text, start, end, lead, trail

    # (d) Substring search near start (window lookup + global fallback)
    for _, t_buf in buffer_pairs:
        if t_buf is None:
            continue

        if start is not None and end is not None:
            window_radius = 4000
            w_start = max(0, start - window_radius)
            w_end = min(len(t_buf), end + window_radius)
            loc_idx = t_buf[w_start:w_end].find(stored_text)
            if loc_idx != -1:
                act_start = w_start + loc_idx
                act_end = act_start + len(stored_text)
                lead = t_buf[max(0, act_start - context_chars):act_start]
                trail = t_buf[act_end:min(len(t_buf), act_end + context_chars)]
                return True, stored_text, act_start, act_end, lead, trail

        g_idx = t_buf.find(stored_text)
        if g_idx != -1:
            act_start = g_idx
            act_end = act_start + len(stored_text)
            lead = t_buf[max(0, act_start - context_chars):act_start]
            trail = t_buf[act_end:min(len(t_buf), act_end + context_chars)]
            return True, stored_text, act_start, act_end, lead, trail

    # Fallback unverified: keep stored_text intact, best effort on context bounds
    ref_buf = raw_text_norm or raw_text_crlf
    if ref_buf and start is not None and end is not None and 0 <= start <= len(ref_buf):
        lead = ref_buf[max(0, start - context_chars):start]
        trail = ref_buf[end:min(len(ref_buf), end + context_chars)] if 0 <= end <= len(ref_buf) else ""
    else:
        lead = ""
        trail = ""

    return False, stored_text, start, end, lead, trail


def load_context_wrapped_seed_positives(
    seed_file: Path,
    corpus_dir: Path,
    context_chars: int = 75,
) -> tuple[dict[str, list[dict[str, Any]]], int, int, int]:
    """
    Extracts verified positive spans per category from the seed annotations JSON
    and wraps each with leading and trailing document context.

    Returns:
      (positives_by_cat, total_spans, verified_spans, indexed_filings_count)
    """
    if not seed_file.exists():
        raise FileNotFoundError(f"Seed annotations file not found: {seed_file}")

    with open(seed_file, "r", encoding="utf-8-sig") as f:
        tasks = json.load(f)

    cik_map = build_cik_to_filing_map(corpus_dir)
    cache = FilingBufferCache(cik_map)

    positives_by_cat: dict[str, list[dict[str, Any]]] = {c: [] for c in TAXONOMY_CATEGORIES}
    total_spans = 0
    verified_spans = 0

    for task in tasks:
        if not isinstance(task, dict):
            continue
        data = task.get("data", {}) if isinstance(task.get("data"), dict) else {}
        cname = data.get("company_name", "")
        cik = str(data.get("cik", "")).zfill(10)
        data_text = data.get("text")

        raw_b, raw_t_crlf, raw_b_norm, raw_t_norm = cache.get_filing_buffers(cik)

        for ann in task.get("annotations", []):
            if not isinstance(ann, dict) or ann.get("was_cancelled"):
                continue
            for res in ann.get("result", []):
                if not isinstance(res, dict):
                    continue
                val = res.get("value", {})
                if not isinstance(val, dict):
                    continue
                start = val.get("start")
                end = val.get("end")
                labels = val.get("labels", [])
                if start is None or end is None:
                    continue

                stored_text = val.get("text")
                if isinstance(stored_text, list):
                    stored_text = stored_text[0] if stored_text else ""
                elif stored_text is None:
                    stored_text = ""
                else:
                    stored_text = str(stored_text)

                for label in labels:
                    if label not in positives_by_cat:
                        continue

                    total_spans += 1
                    matched, target_span, act_start, act_end, lead_ctx, trail_ctx = resolve_context_wrapped_span(
                        stored_text=stored_text,
                        start=start,
                        end=end,
                        raw_bytes=raw_b,
                        raw_text_crlf=raw_t_crlf,
                        raw_bytes_norm=raw_b_norm,
                        raw_text_norm=raw_t_norm,
                        task_data_text=data_text,
                        context_chars=context_chars,
                    )
                    if matched:
                        verified_spans += 1

                    positives_by_cat[label].append(
                        {
                            "company": cname,
                            "cik": cik,
                            "start": act_start,
                            "end": act_end,
                            "matched": matched,
                            "leading_context": lead_ctx,
                            "target_span": target_span,
                            "trailing_context": trail_ctx,
                            "wrapped_display": (
                                f"...{lead_ctx} [VERIFIED_TARGET_START] {target_span} "
                                f"[VERIFIED_TARGET_END] {trail_ctx}..."
                            ),
                        }
                    )

    unique_indexed_filings = len(set(cik_map.values()))
    return positives_by_cat, total_spans, verified_spans, unique_indexed_filings


def load_context_wrapped_false_positives(
    diag_file: Path | None,
    corpus_dir: Path,
    context_chars: int = 75,
) -> tuple[dict[str, list[dict[str, Any]]], int, int]:
    """
    Extracts recurring False Positive counterexamples per category from Stage 2
    diagnostics and wraps them with document context if filing text is available.

    Returns:
      (fps_by_cat, total_fps, verified_fps)
    """
    fps_by_cat: dict[str, list[dict[str, Any]]] = {c: [] for c in TAXONOMY_CATEGORIES}
    if diag_file is None or not diag_file.exists():
        return fps_by_cat, 0, 0

    with open(diag_file, "r", encoding="utf-8-sig") as f:
        diag = json.load(f)

    cik_map = build_cik_to_filing_map(corpus_dir)
    cache = FilingBufferCache(cik_map)

    total_fps = 0
    verified_fps = 0

    for cat in TAXONOMY_CATEGORIES:
        cat_data = diag.get(cat, {})
        if not isinstance(cat_data, dict):
            continue

        raw_fps = cat_data.get("fp_spans", []) or []
        for fp in raw_fps:
            if not isinstance(fp, dict):
                continue
            cname = fp.get("company", "")
            cik = str(fp.get("cik", "")).zfill(10)
            start = fp.get("start")
            end = fp.get("end")
            fp_text = fp.get("text", "")
            if not fp_text:
                continue

            total_fps += 1
            raw_b, raw_t_crlf, raw_b_norm, raw_t_norm = cache.get_filing_buffers(cik)

            matched, target_fp, act_start, act_end, lead_ctx, trail_ctx = resolve_context_wrapped_span(
                stored_text=fp_text,
                start=start,
                end=end,
                raw_bytes=raw_b,
                raw_text_crlf=raw_t_crlf,
                raw_bytes_norm=raw_b_norm,
                raw_text_norm=raw_t_norm,
                task_data_text=None,
                context_chars=context_chars,
            )
            if matched:
                verified_fps += 1

            wrapped = (
                f"...{lead_ctx} [FP_DISTRACTOR_START] {target_fp} [FP_DISTRACTOR_END] {trail_ctx}..."
                if (lead_ctx or trail_ctx)
                else f"[FP_DISTRACTOR]: {target_fp}"
            )

            fps_by_cat[cat].append(
                {
                    "company": cname,
                    "cik": cik,
                    "start": act_start,
                    "end": act_end,
                    "matched": matched,
                    "target_span": target_fp,
                    "leading_context": lead_ctx,
                    "trailing_context": trail_ctx,
                    "wrapped_display": wrapped,
                }
            )

    return fps_by_cat, total_fps, verified_fps


# ---------------------------------------------------------------------------
# True Company-Stratified Sampling
# ---------------------------------------------------------------------------
def company_stratified_sample(
    items: list[dict[str, Any]],
    k: int,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """
    Deterministically samples up to k items using round-robin selection across unique companies.

    Prevents span-heavy utility/energy issuers from crowding out financial and technology filers.
    """
    if len(items) <= k:
        return list(items)

    rng = random.Random(seed)

    buckets: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        comp = item.get("company") or "Unknown"
        buckets.setdefault(comp, []).append(item)

    companies = sorted(buckets.keys())
    for comp in companies:
        buckets[comp].sort(key=lambda x: (x.get("start") if x.get("start") is not None else 0))
        rng.shuffle(buckets[comp])

    rng.shuffle(companies)

    sampled: list[dict[str, Any]] = []
    active_companies = [c for c in companies if buckets[c]]

    while active_companies and len(sampled) < k:
        next_round: list[str] = []
        for comp in active_companies:
            if buckets[comp]:
                sampled.append(buckets[comp].pop(0))
                if len(sampled) == k:
                    break
            if buckets[comp]:
                next_round.append(comp)
        active_companies = next_round

    return sampled


# ---------------------------------------------------------------------------
# Category Prompt Payload Construction
# ---------------------------------------------------------------------------
CATEGORY_DOMAIN_SPECIFICATIONS: dict[str, str] = {
    "Decarbonization": (
        "TARGET: Operational corporate greenhouse gas (GHG) reduction actions, Scope 1/2/3 absolute or intensity targets, "
        "net-zero roadmaps, renewable energy procurement/generation (wind, solar, hydro, PPAs, VPPA), energy efficiency "
        "projects, alternative/sustainable fuels, methane flaring/leak abatement, and carbon capture (CCS/CCUS).\n"
        "EXCLUSIONS & BOUNDARIES: Exclude generic environmental management, non-GHG emissions, PFAS, Superfund/CERCLA remediation, "
        "waste reduction, packaging, and non-climate capex. Mandatory climate legislation routes to Regulatory Risk; "
        "reputational risk of failing targets routes to Transition Risk."
    ),
    "Transition Risk": (
        "TARGET: Market, financial, strategic, reputational, or capital-access risks arising from society's response to climate change. "
        "Includes shifting consumer or investor preferences, ESG ratings/activist scrutiny, restricted access to capital or fossil divestment, "
        "stranded fossil assets, carbon credit cost exposure, technology transition costs, and explicit qualifiers/hedging that climate "
        "goals may fail due to emerging tech, policy changes, or third-party dependencies.\n"
        "EXCLUSIONS & BOUNDARIES: Exclude government statutes/mandates (Regulatory Risk), acute/chronic storm damage (Physical Risk), "
        "and operational carbon reduction projects (Decarbonization)."
    ),
    "Physical Risk": (
        "TARGET: Acute meteorological hazards (hurricanes, wildfires, tornadoes, floods, extreme freezes, severe convective storms) "
        "and chronic climatic shifts (prolonged drought, water scarcity, mean temperature rise, sea-level rise) causing operational disruptions, "
        "supply-chain interruptions, increased insurance premiums, property damage, or utility outages.\n"
        "EXCLUSIONS & BOUNDARIES: Exclude generic supply chain delays, non-climate utility disruptions, generic commodity price volatility, "
        "geopolitical conflict, cyberattacks, and earthquakes unless explicitly attributed to climate change or weather extremes."
    ),
    "Green Financing": (
        "TARGET: Dedicated climate or sustainable financing instruments, facilities, and capital transactions. Includes green bonds, "
        "sustainability bonds, sustainability-linked loans (SLLs) or credit facilities with emissions KPIs, clean-energy tax credits "
        "(PTC, ITC, Section 45/48, IRA clean energy credits), tax-equity investments in wind/solar projects, clean power variable interest "
        "entities (VIEs), climate investment funds, and bank sustainable-finance lending/underwriting commitments.\n"
        "EXCLUSIONS & BOUNDARIES: Exclude routine corporate debt, generic revolving credit facilities, general environmental compliance spending, "
        "general capex, and standalone summaries of IRA tax statutes lacking a company-specific financing transaction."
    ),
    "Governance": (
        "TARGET: Board-level and executive structures dedicated to climate risk management. Includes board or committee climate oversight "
        "(e.g., Sustainability Committee, Nominating & Corporate Governance Committee climate charter), executive compensation tied to GHG/climate "
        "metrics, integration of climate into Enterprise Risk Management (ERM) or scenario analysis (2C/1.5C pathways), internal climate audit "
        "controls, climate framework reporting alignment (TCFD, SASB, ISSB), and third-party GHG emissions data assurance.\n"
        "EXCLUSIONS & BOUNDARIES: Exclude generic board independence, audit committee oversight of financial reports, generic executive strategy, "
        "general ERM without climate focus, cybersecurity oversight, and generic diversity/HR policies."
    ),
    "Regulatory Risk": (
        "TARGET: Government legislation, administrative rules, mandatory disclosure statutes, carbon pricing mechanisms, and climate lawsuits. "
        "Includes SEC climate disclosure rules, California climate laws (SB 253 / SB 261), EU CSRD, ISSB mandates, EPA Clean Air Act GHG standards, "
        "carbon taxes, emissions-trading systems (EU ETS, Cap-and-Trade compliance obligations), low-carbon fuel standards (LCFS), "
        "and tort/statutory climate change litigation.\n"
        "EXCLUSIONS & BOUNDARIES: Exclude non-climate environmental regulations (PFAS, CERCLA, Clean Water Act non-GHG permits, hazardous waste, "
        "OSHA, RoHS), non-climate litigation (patent, antitrust, product liability), and trade sanctions/tariffs."
    ),
}


def build_category_synthesis_prompt(
    category: str,
    positives: list[dict[str, Any]],
    false_positives: list[dict[str, Any]],
) -> str:
    """Builds the complete instruction prompt for synthesizing labeling functions for a single category."""
    domain_spec = CATEGORY_DOMAIN_SPECIFICATIONS.get(category, "")

    pos_lines = []
    for i, ex in enumerate(positives, start=1):
        pos_lines.append(
            f"--- Positive Seed Example #{i} ---\n"
            f"Company: {ex['company']} (CIK: {ex['cik']})\n"
            f"Byte/Char Range: [{ex['start']}:{ex['end']}]\n"
            f"Context Window:\n{ex['wrapped_display']}\n"
            f"Target Span: {json.dumps(ex['target_span'], ensure_ascii=False)}\n"
        )
    pos_block = "\n".join(pos_lines) if pos_lines else "No positive seed examples available."

    fp_lines = []
    for j, fp in enumerate(false_positives, start=1):
        fp_lines.append(
            f"--- Stage 2 False Positive Counterexample #{j} ---\n"
            f"Company: {fp['company']} (CIK: {fp['cik']})\n"
            f"Byte/Char Range: [{fp['start']}:{fp['end']}]\n"
            f"Context Window:\n{fp['wrapped_display']}\n"
            f"False Distractor Text: {json.dumps(fp['target_span'], ensure_ascii=False)}\n"
            f"Notice: This passage was falsely matched as {category} in Stage 2. Your synthesized rulebook MUST NOT match this "
            f"text, or must actively veto it using 'negative_patterns'.\n"
        )
    fp_block = "\n".join(fp_lines) if fp_lines else "No false positive counterexamples provided for this category."

    prompt = f"""You are an expert computational linguist and regulatory regex engineer designing Stage 3 Counterexample-Guided Regular Expression Synthesis (CoGRES) labeling functions (LFs) for extracting corporate climate disclosures from SEC Form 10-K filings.

YOUR TASK:
Synthesize 4 to 8 modular, single-purpose Python `re` labeling functions for the single taxonomy category: **{category}**.

DOMAIN SPECIFICATION FOR {category.upper()}:
{domain_spec}

SYNTHESIS ARCHITECTURE & REGEX ENGINEERING RULES:
1. MODULARITY: Each rule must target a single, distinct linguistic pattern or thematic disclosure mechanism represented in the positive examples below.
2. ANCHOR LEXICON & BOUNDED PROXIMITY (CRITICAL BOUNDARY POLARITY):
   - Combine core semantic domain terms (e.g., specific emissions stems, tax credit identifiers, board committee titles, physical weather events) with bounded token/word proximity gaps.
   - ALWAYS use trailing-separator bounded proximity gaps such as `\\W+(?:\\w+\\W+){{0,25}}` or `\\s+(?:\\S+\\s+){{0,20}}` between anchor terms and qualifying predicates (example: `\\breduc(?:e|ed|ing)\\W+(?:\\w+\\W+){{0,12}}\\b(?:greenhouse\\s+gas|GHG)\\b`).
   - NEVER use inverted-polarity gaps such as `(?:\\W+\\w+){{0,25}}` or `(?:\\s+\\S+){{0,20}}` immediately before `\\b` or a word token: those end on `\\w+`/`\\S+` and are mathematically unmatchable in Python `re`.
   - When placing an optional group inside a proximity chain, fold its trailing separator inside the optional group (e.g. `(?:(?:\\$\\s*\\d|\\b(?:million|billion)\\b)\\W+)?`) so skipping the optional group never requires two consecutive spaces.
   - NEVER include leading or trailing literal spaces in any regex pattern string.
   - NEVER use unbounded wildcards `.*` or `.+` (greedy or lazy) across proximity gaps.
   - Keep all regular expressions case-insensitive (execution is wrapped with `re.IGNORECASE`).
3. NEGATIVE PATTERNS (COUNTEREXAMPLE VETOES):
   - For each rule, formulate 1 to 5 targeted negative regular expressions in `negative_patterns`.
   - If ANY negative pattern matches in the candidate sentence/paragraph, the labeling function match is vetoed.
   - Actively target the Stage 2 False Positive counterexamples provided below (e.g. non-climate legal proceedings, PFAS/hazardous waste, routine credit rating downgrades, general capex, cyber, tobacco, GDPR).
   - Avoid vetoing legitimate multi-label co-occurrences in the verified positive examples below (for example, do not veto a positive Decarbonization target solely because the same sentence also cites a climate law).
4. EXPANSION MODE:
   - Assign `expansion_mode`: `"sentence"` for discrete quantitative metrics or targets; `"paragraph"` for narrative disclosures or risk discussions.
5. NO REDOS: Avoid nested unbounded quantifiers such as `(a+)+` or `(.*)*` that can trigger catastrophic backtracking.

=============================================================================
VERIFIED POSITIVE TRAINING EXAMPLES ({len(positives)} spans, wrapped with +/-75c context):
=============================================================================
{pos_block}

=============================================================================
STAGE 2 FALSE POSITIVE COUNTEREXAMPLES ({len(false_positives)} spans to actively veto):
=============================================================================
{fp_block}

Produce 4 to 8 high-precision labeling function rules adhering strictly to the CategoryRulebook schema.
"""
    return prompt


# ---------------------------------------------------------------------------
# Review Markdown Exporter
# ---------------------------------------------------------------------------
def write_rulebook_markdown_review(
    output_md: Path,
    rulebook_data: dict[str, list[dict[str, Any]]],
    metadata: dict[str, Any],
    categories: list[str],
) -> None:
    """Writes a clean, human-readable review document grouping rules by category."""
    output_md.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [
        "# Stage 3 CoGRES Rulebook Review Document",
        "",
        f"- **Generated (UTC):** {datetime.now(timezone.utc).isoformat()}",
        f"- **Synthesizing Model:** `{metadata.get('model', 'N/A')}`",
        f"- **Thinking Level:** `{metadata.get('thinking_level', 'None')}`",
        f"- **Temperature:** `{metadata.get('temperature', 'Default')}`",
        f"- **Seed File:** `{metadata.get('seed_file', 'N/A')}`",
        f"- **Diagnostics File:** `{metadata.get('diagnostics_file', 'N/A')}`",
        f"- **Total Rules Synthesized:** {metadata.get('total_rules', 0)}",
        f"- **Total Compile Errors:** {metadata.get('total_compile_errors', 0)} (patterns + negative patterns)",
        f"- **Total ReDoS Warnings:** {metadata.get('total_redos_warnings', 0)} (patterns + negative patterns)",
        f"- **Total Polarity Warnings:** {metadata.get('total_polarity_warnings', 0)} (unmatchable gap polarity)",
        f"- **Total Dead Rules (0 Sample Positive Hits):** {metadata.get('total_dead_rule_warnings', 0)}",
        "",
        "---",
        "",
    ]

    for cat in categories:
        rules = rulebook_data.get(cat, [])
        lines.append(f"## {cat} ({len(rules)} Rules)")
        lines.append("")
        if not rules:
            lines.append("*No rules generated for this category.*")
            lines.append("")
            continue

        for r in rules:
            rule_id = r.get("rule_id", "UNKNOWN")
            desc = r.get("description", "")
            exp_mode = r.get("expansion_mode", "sentence")
            anchor = ", ".join(r.get("anchor_lexicon", []))
            pat = r.get("pattern", "")
            neg_pats = r.get("negative_patterns", [])
            neg_lints = r.get("negative_patterns_lint", [])
            rationale = r.get("rationale", "")
            comp_err = r.get("compile_error")
            redos_warn = r.get("redos_warning", False)
            redos_msg = r.get("redos_warning_msg")
            pol_warn = r.get("polarity_warning", False)
            pol_msg = r.get("polarity_warning_msg")
            smoke = r.get("packet_smoke_test", {})

            lines.append(f"### `{rule_id}`")
            lines.append(f"- **Description:** {desc}")
            lines.append(f"- **Expansion Mode:** `{exp_mode}`")
            lines.append(f"- **Anchor Lexicon:** `{anchor}`")
            lines.append(f"- **Rationale:** {rationale}")

            status_flags = []
            if comp_err:
                status_flags.append(f"[FAIL] **Compile Error:** `{comp_err}`")
            if pol_warn:
                status_flags.append(f"[FAIL] **Polarity Error:** {pol_msg}")
            if redos_warn:
                status_flags.append(f"[WARN] **ReDoS Warning:** {redos_msg}")
            if not status_flags:
                status_flags.append("[OK] Valid syntax, safe polarity, no unbounded wildcards")
            lines.append(f"- **Pattern Linter Status:** {' | '.join(status_flags)}")

            if smoke.get("evaluated"):
                smoke_line = (
                    f"Positives: {smoke['sample_pos_retained']}/{smoke['sample_pos_total']} retained "
                    f"(triggered={smoke['sample_pos_triggered']}, vetoed={smoke['sample_pos_vetoed']}) | "
                    f"FPs: {smoke['sample_fp_leaked']}/{smoke['sample_fp_total']} leaked "
                    f"(triggered={smoke['sample_fp_triggered']}, vetoed={smoke['sample_fp_vetoed']})"
                )
                if smoke.get("dead_rule_warning"):
                    smoke_line += " | [WARN] DEAD RULE (0 sampled positive hits)"
                if smoke.get("over_veto_warning"):
                    smoke_line += " | [WARN] OVER-VETOING POSITIVES"
                lines.append(f"- **Packet Smoke Test:** {smoke_line}")

            lines.append("")
            lines.append("```regex")
            lines.append(pat)
            lines.append("```")
            lines.append("")

            if neg_pats:
                lines.append("**Negative Patterns (Vetoes):**")
                for i, np in enumerate(neg_pats):
                    nl = neg_lints[i] if i < len(neg_lints) else {}
                    np_flags = []
                    if nl.get("compile_error"):
                        np_flags.append(f"[FAIL] Compile Error: `{nl['compile_error']}`")
                    if nl.get("polarity_warning"):
                        np_flags.append(f"[FAIL] Polarity Error: {nl.get('polarity_warning_msg')}")
                    if nl.get("redos_warning"):
                        np_flags.append(f"[WARN] ReDoS Warning: {nl.get('redos_warning_msg')}")
                    flag_str = f" ({' | '.join(np_flags)})" if np_flags else ""
                    lines.append(f"- `{np}`{flag_str}")
                lines.append("")
            else:
                lines.append("*No negative patterns specified.*")
                lines.append("")

        lines.append("---")
        lines.append("")

    tmp_md = output_md.with_suffix(output_md.suffix + ".tmp")
    tmp_md.write_text("\n".join(lines), encoding="utf-8")
    tmp_md.replace(output_md)


# ---------------------------------------------------------------------------
# CLI & Execution Orchestrator
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Stage 3 Counterexample-Guided Regular Expression Synthesis (CoGRES) Rulebook Composer"
    )
    parser.add_argument(
        "--seed-file",
        type=Path,
        default=DEFAULT_SEED_FILE,
        help="Path to locked human-verified seed annotations JSON",
    )
    parser.add_argument(
        "--diagnostics-file",
        type=Path,
        default=DEFAULT_DIAG_FILE,
        help="Optional path to latest Stage 2 diagnostics JSON for FP counterexamples",
    )
    parser.add_argument(
        "--corpus-dir",
        type=Path,
        default=DEFAULT_CORPUS_DIR,
        help="Path to directory containing raw seed 10-K text filings",
    )
    parser.add_argument(
        "--categories",
        nargs="+",
        choices=TAXONOMY_CATEGORIES,
        default=TAXONOMY_CATEGORIES,
        help="Optional subset of taxonomy categories to synthesize (default: all 6 categories)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Ignore any existing categories in --output-json and start from an empty rulebook",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gemini-2.5-pro",
        help="Gemini API model ID for rule synthesis",
    )
    parser.add_argument(
        "--thinking-level",
        type=str,
        default=None,
        help="Optional thinking level for Gemini models (e.g. 'low' or 'high')",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="Optional sampling temperature (default: None, letting thinking models use default)",
    )
    parser.add_argument(
        "--list-models",
        action="store_true",
        help="List available models via google-genai client.models.list() and exit",
    )
    parser.add_argument(
        "--max-positives-per-cat",
        type=int,
        default=25,
        help="Stratified positive sample limit per category (default: 25)",
    )
    parser.add_argument(
        "--max-fps-per-cat",
        type=int,
        default=15,
        help="Stratified FP counterexample limit per category (default: 15)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for deterministic stratified sampling (default: 42)",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=DEFAULT_OUTPUT_JSON,
        help="Output path for linted draft rulebook JSON",
    )
    parser.add_argument(
        "--output-md",
        type=Path,
        default=DEFAULT_OUTPUT_MD,
        help="Output path for readable markdown review document",
    )
    parser.add_argument(
        "--api-key-file",
        type=Path,
        default=None,
        help="Optional path to file containing GEMINI_API_KEY",
    )
    parser.add_argument(
        "--skip-smoke-test",
        action="store_true",
        help="Skip in-memory packet smoke testing of synthesized rules (static linting only)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Builds category prompt payloads, prints token/character budgets to stdout, and exits without API calls",
    )

    args = parser.parse_args()
    target_categories: list[str] = list(dict.fromkeys(args.categories))

    # Handle API Key
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if args.api_key_file and args.api_key_file.exists():
        api_key = args.api_key_file.read_text(encoding="utf-8").strip()

    # 1. Handle --list-models flag
    if args.list_models:
        if not api_key:
            print("[HALT] GEMINI_API_KEY (or GOOGLE_API_KEY) required to list models.", flush=True)
            sys.exit(1)
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            print("\nAvailable Gemini Models supporting content generation:")
            print("---------------------------------------------------------")
            for m in client.models.list(config={"page_size": 100}):
                actions = getattr(m, "supported_actions", [])
                if "generateContent" in actions:
                    name = getattr(m, "name", str(m))
                    disp = getattr(m, "display_name", "")
                    print(f"  {name:36} | {disp}")
            print("---------------------------------------------------------")
            sys.exit(0)
        except Exception as exc:
            print(f"[HALT - API ERROR] Failed to list models: {exc}", flush=True)
            sys.exit(1)

    # 2. Pre-flight verification of input files
    if not args.seed_file.exists():
        print(f"[HALT] Seed file not found: {args.seed_file}", flush=True)
        sys.exit(1)
    if not args.corpus_dir.exists():
        print(f"[HALT] Corpus directory not found: {args.corpus_dir}", flush=True)
        sys.exit(1)

    # Load existing categories unless --overwrite is set
    if args.overwrite:
        rulebook_results: dict[str, list[dict[str, Any]]] = {}
        category_records: dict[str, dict[str, Any]] = {}
    else:
        rulebook_results, category_records = load_existing_rulebook_state(args.output_json)

    preserved_cats = [c for c in rulebook_results if c not in target_categories]

    print("\n================ STAGE 3 CoGRES RULEBOOK COMPOSER ================", flush=True)
    print(f"Seed annotations file  : {args.seed_file}", flush=True)
    print(f"Diagnostics file (FPs) : {args.diagnostics_file or 'None'}", flush=True)
    print(f"Corpus directory       : {args.corpus_dir}", flush=True)
    print(f"Target categories      : {', '.join(target_categories)}", flush=True)
    print(f"Preserved categories   : {', '.join(preserved_cats) if preserved_cats else 'None'}", flush=True)
    print(f"Model ID               : {args.model}", flush=True)
    print(f"Thinking Level         : {args.thinking_level or 'Default (None)'}", flush=True)
    print(f"Temperature            : {args.temperature if args.temperature is not None else 'Default (None)'}", flush=True)
    print(f"Sampling parameters    : max_pos={args.max_positives_per_cat}, max_fps={args.max_fps_per_cat}, seed={args.seed}", flush=True)
    print(f"Packet smoke test      : {'DISABLED' if args.skip_smoke_test else 'ENABLED (in-memory on sampled packet)'}", flush=True)
    print(f"Output JSON            : {args.output_json}", flush=True)
    print(f"Output Review MD       : {args.output_md}", flush=True)
    print(f"Execution mode         : {'DRY RUN (No API calls)' if args.dry_run else 'LIVE API CALLS (per-category checkpointing)'}", flush=True)
    print("===================================================================\n", flush=True)

    # 3. Load verified positive spans and false positive counterexamples
    print("[1/3] Loading context-wrapped positive seed spans (+/-75c)...", flush=True)
    all_positives, total_pos_spans, verified_pos_spans, filings_indexed = load_context_wrapped_seed_positives(
        args.seed_file, args.corpus_dir, context_chars=75
    )
    pos_verified_rate = (verified_pos_spans / total_pos_spans * 100) if total_pos_spans > 0 else 0.0

    print("[2/3] Loading Stage 2 False Positive counterexamples (+/-75c)...", flush=True)
    all_fps, total_fps, verified_fps = load_context_wrapped_false_positives(
        args.diagnostics_file, args.corpus_dir, context_chars=75
    )
    fps_verified_rate = (verified_fps / total_fps * 100) if total_fps > 0 else 0.0

    print("\n[CORPUS & CONTEXT VERIFICATION]")
    print(f"  Filings indexed (rglob)  : {filings_indexed} raw 10-K files")
    print(f"  Seed Positives Verified  : {verified_pos_spans}/{total_pos_spans} ({pos_verified_rate:.2f}%)")
    print(f"  Diagnostics FPs Verified : {verified_fps}/{total_fps} ({fps_verified_rate:.2f}%)")

    # 4. Company-stratified round-robin sampling & prompt packet assembly per category
    print("\n[3/3] Assembling per-category prompt packets (company round-robin)...", flush=True)

    category_packets: dict[str, dict[str, Any]] = {}
    total_chars = 0
    total_est_tokens = 0

    for cat in target_categories:
        cat_pos = all_positives.get(cat, [])
        cat_fps = all_fps.get(cat, [])

        sampled_pos = company_stratified_sample(cat_pos, args.max_positives_per_cat, seed=args.seed)
        sampled_fps = company_stratified_sample(cat_fps, args.max_fps_per_cat, seed=args.seed)

        prompt_str = build_category_synthesis_prompt(cat, sampled_pos, sampled_fps)
        char_count = len(prompt_str)
        est_tokens = char_count // 4

        total_chars += char_count
        total_est_tokens += est_tokens

        category_packets[cat] = {
            "total_positives_available": len(cat_pos),
            "sampled_positives": len(sampled_pos),
            "total_fps_available": len(cat_fps),
            "sampled_fps": len(sampled_fps),
            "sampled_pos_items": sampled_pos,
            "sampled_fp_items": sampled_fps,
            "prompt_text": prompt_str,
            "char_count": char_count,
            "est_tokens": est_tokens,
            "sample_positive": sampled_pos[0] if sampled_pos else None,
            "sample_fp": sampled_fps[0] if sampled_fps else None,
        }

    # Print summary table of prompt budgets
    print("\n================== CATEGORY PROMPT PACKET BUDGETS ==================")
    print(f"{'Category':18} | {'Pos (Samp/Avail)':16} | {'FPs (Samp/Avail)':16} | {'Characters':12} | {'Est. Tokens':12}")
    print("-" * 84)
    for cat, p in category_packets.items():
        pos_str = f"{p['sampled_positives']}/{p['total_positives_available']}"
        fps_str = f"{p['sampled_fps']}/{p['total_fps_available']}"
        print(f"{cat:18} | {pos_str:16} | {fps_str:16} | {p['char_count']:12,d} | {p['est_tokens']:12,d}")
    print("-" * 84)
    print(f"{'TOTAL BATCH':18} | {'-':16} | {'-':16} | {total_chars:12,d} | {total_est_tokens:12,d}")
    print("====================================================================\n")

    # 5. Handle --dry-run
    if args.dry_run:
        print(f"[DRY-RUN MODE ACTIVE] Verified packet assembly for {len(target_categories)} categories:")
        print(f"  - Filings indexed          : {filings_indexed}")
        print(f"  - Seed positives verified  : {verified_pos_spans}/{total_pos_spans} ({pos_verified_rate:.2f}%)")
        print(f"  - Diagnostics FPs verified : {verified_fps}/{total_fps} ({fps_verified_rate:.2f}%)")
        print(f"  - Preserved existing cats  : {', '.join(preserved_cats) if preserved_cats else 'None'}")
        print(f"  - Total prompt payload size: {total_chars:,} characters (~{total_est_tokens:,} estimated tokens)")
        print(f"  - Target Gemini model      : {args.model}")
        print(f"  - Thinking Level           : {args.thinking_level or 'Default (None)'}")
        print(f"  - Temperature              : {args.temperature if args.temperature is not None else 'Default (None)'}")
        print("  - Estimated API batch cost : ~$0.05 - $0.15 total across all 6 categories")

        preview_cat = "Green Financing" if "Green Financing" in category_packets else target_categories[0]
        print(f"\n--- Sample Wrapped Positive Span (Category: {preview_cat}) ---")
        gf_sample = category_packets[preview_cat]["sample_positive"]
        if gf_sample:
            print(f"Company: {gf_sample['company']} (CIK: {gf_sample['cik']}, Range: [{gf_sample['start']}:{gf_sample['end']}], Matched: {gf_sample['matched']})")
            print(f"Leading context (75c) : {json.dumps(gf_sample['leading_context'], ensure_ascii=False)}")
            print(f"Target positive span  : {json.dumps(gf_sample['target_span'], ensure_ascii=False)}")
            print(f"Trailing context (75c): {json.dumps(gf_sample['trailing_context'], ensure_ascii=False)}")
            print(f"Wrapped representation: {gf_sample['wrapped_display']}")
        else:
            print(f"No {preview_cat} positive sample available.")

        print(f"\n--- Sample False Positive Counterexample (Category: {preview_cat}) ---")
        gf_fp = category_packets[preview_cat]["sample_fp"]
        if gf_fp:
            print(f"Company: {gf_fp['company']} (CIK: {gf_fp['cik']}, Range: [{gf_fp['start']}:{gf_fp['end']}], Matched: {gf_fp['matched']})")
            print(f"Wrapped representation: {gf_fp['wrapped_display']}")
        else:
            print(f"No {preview_cat} FP sample available.")

        print("\n[DRY RUN COMPLETE] Prompt packets verified successfully. Exiting without making API calls.")
        sys.exit(0)

    # -----------------------------------------------------------------------
    # Live Gemini API Execution (Checkpoints after every successful category)
    # -----------------------------------------------------------------------
    if not api_key:
        print("[HALT] GEMINI_API_KEY (or GOOGLE_API_KEY) required for live synthesis.", flush=True)
        sys.exit(1)

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    print(f"[LIVE SYNTHESIS] Commencing structured regex synthesis via model: {args.model}...", flush=True)

    config_kwargs: dict[str, Any] = {
        "response_mime_type": "application/json",
        "response_schema": CategoryRulebook,
    }
    if args.temperature is not None:
        config_kwargs["temperature"] = args.temperature
    if args.thinking_level:
        config_kwargs["thinking_config"] = types.ThinkingConfig(thinking_level=args.thinking_level)

    gen_config = types.GenerateContentConfig(**config_kwargs)

    failed_categories: list[str] = []
    latest_metadata: dict[str, Any] | None = None

    for cat in target_categories:
        pkt = category_packets[cat]
        prompt_str = pkt["prompt_text"]
        print(f"\n[API CALL] Synthesizing labeling functions for {cat} (~{len(prompt_str) // 4:,} tokens)...", flush=True)

        usage_meta: dict[str, Any] = {}
        try:
            response = client.models.generate_content(
                model=args.model,
                contents=prompt_str,
                config=gen_config,
            )
            cat_rulebook = CategoryRulebook.model_validate_json(response.text)
            raw_rules = [r.model_dump() for r in cat_rulebook.rules]

            if getattr(response, "usage_metadata", None):
                um = response.usage_metadata
                usage_meta = {
                    "prompt_token_count": getattr(um, "prompt_token_count", 0),
                    "candidates_token_count": getattr(um, "candidates_token_count", 0),
                    "total_token_count": getattr(um, "total_token_count", 0),
                    "thoughts_token_count": getattr(um, "thoughts_token_count", 0),
                }
        except Exception as exc:
            print(f"[ERROR] Failed to synthesize rules for {cat}: {exc}", flush=True)
            print(f"  -> Preserving any prior saved rules for {cat} and checkpointing completed work.", flush=True)
            failed_categories.append(cat)
            continue

        if not raw_rules:
            print(f"[WARN] Model returned 0 rules for {cat}; preserving prior saved rules if any.", flush=True)
            failed_categories.append(cat)
            continue

        # Run static safety, ReDoS, polarity linting, and optional in-memory packet smoke test
        linted_rules = []
        cat_dead_rules = 0
        cat_polarity_warnings = 0

        for r in raw_rules:
            r["category"] = cat  # enforce canonical category label
            lr = lint_rule_entry(r)
            if lr.get("polarity_warning"):
                cat_polarity_warnings += 1
            for neg_lint in lr.get("negative_patterns_lint", []):
                if neg_lint.get("polarity_warning"):
                    cat_polarity_warnings += 1

            if not args.skip_smoke_test:
                smoke = smoke_test_rule_on_packet(
                    lr,
                    sampled_positives=pkt["sampled_pos_items"],
                    sampled_fps=pkt["sampled_fp_items"],
                )
                lr["packet_smoke_test"] = smoke
                if smoke.get("dead_rule_warning"):
                    cat_dead_rules += 1

            linted_rules.append(lr)

        rulebook_results[cat] = linted_rules
        category_records[cat] = {
            "rules_count": len(linted_rules),
            "polarity_warnings": cat_polarity_warnings,
            "dead_rule_warnings": cat_dead_rules,
            "usage_metadata": usage_meta,
        }

        latest_metadata = save_rulebook_checkpoint(
            output_json=args.output_json,
            output_md=args.output_md,
            rulebook_results=rulebook_results,
            category_records=category_records,
            args=args,
        )
        print(
            f"  -> Generated & checkpointed {len(linted_rules)} rules for {cat}. "
            f"(Tokens: {usage_meta.get('total_token_count', 'N/A')} | "
            f"Polarity warns: {cat_polarity_warnings} | Dead rules: {cat_dead_rules} | "
            f"Total saved rules: {latest_metadata['total_rules']})",
            flush=True,
        )

    if latest_metadata is None and rulebook_results:
        latest_metadata = save_rulebook_checkpoint(
            output_json=args.output_json,
            output_md=args.output_md,
            rulebook_results=rulebook_results,
            category_records=category_records,
            args=args,
        )

    if latest_metadata is not None:
        print(f"\n[OUTPUT] Rulebook JSON saved to: {args.output_json}", flush=True)
        print(f"[OUTPUT] Rulebook Review Markdown saved to: {args.output_md}", flush=True)
        print(
            f"\n[COMPLETE] Stage 3 CoGRES rule synthesis finished "
            f"(categories_saved={len(latest_metadata['taxonomy_categories'])}, "
            f"rules={latest_metadata['total_rules']}, "
            f"compile_errors={latest_metadata['total_compile_errors']}, "
            f"redos_warnings={latest_metadata['total_redos_warnings']}, "
            f"polarity_warnings={latest_metadata['total_polarity_warnings']}, "
            f"dead_rules={latest_metadata['total_dead_rule_warnings']}).",
            flush=True,
        )
    else:
        print("\n[HALT] No categories were synthesized or preserved.", flush=True)
        sys.exit(1)

    if failed_categories:
        print(f"[WARN] Categories that failed in this run (safe to re-run with --categories): {', '.join(failed_categories)}", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()