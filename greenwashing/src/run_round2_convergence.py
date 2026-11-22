"""Stage 2 Phase B (Round 2): Frontier-Assisted Prompt Convergence Loop.

Automates iterative analyst domain prompt refinement between local Qwen 2.5 7B
Instruct runs (on homebox) and Gemini 4 Neon (via the official google-genai SDK),
logging dual-granularity metrics (strict 1-to-1 Hungarian IoU matching alongside
uncoalesced asymmetric Bidirectional Span and Byte Coverage) on every iteration.

Audit artifacts written per iteration under --work_dir:
  - prompts/extraction_prompt_round_2_iter_{k}.txt
  - prompts/extraction_prompt_round_2_iter_{k}.diff
  - eval/qwen_round2_iter_{k}_per_category_metrics.csv
  - eval/qwen_round2_iter_{k}_bidirectional_coverage_metrics.csv
  - eval/qwen_round2_iter_{k}_prompt_upgrade_diagnostics.json
  - neon_audit/neon_call_iter_{k}.json  (payload, thoughts, schema output, token usage)
  - round2_convergence_audit.json       (complete machine-readable ledger)
  - round2_convergence_summary.md       (human-readable summary for Chapter 4 & Round 3)
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

BASE_PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SRC_DIR = BASE_PROJECT_DIR / "src"
DEFAULT_RESOURCES_DIR = BASE_PROJECT_DIR / "resources"


# ---------------------------------------------------------------------------
# Structured Output Schema for Gemini 4 Neon (enforced via response_schema)
# ---------------------------------------------------------------------------
class PromptUpgradeProposal(BaseModel):
    capacity_boundary_reached: bool = Field(
        description=(
            "True ONLY if remaining Bucket 3/4 errors are compact 7B model "
            "attention/context limits rather than addressable prompt ambiguity."
        )
    )
    capacity_boundary_reason: str = Field(
        description="Explanation if capacity_boundary_reached is True; otherwise empty string."
    )
    bucket_1_persistent_fp_fixes: list[str] = Field(
        description="Targeted negative exclusion rules added for persistent false positives."
    )
    bucket_2_newly_induced_fp_fixes: list[str] = Field(
        description="Tightening edits for newly induced false positives from the prior revision."
    )
    bucket_3_fn_recall_fixes: list[str] = Field(
        description="Scope expansions or relaxed exclusions for recall regressions / persistent FNs."
    )
    bucket_4_boundary_split_notes: list[str] = Field(
        description=(
            "Observations on boundary fragmentation where Bidirectional Span/Byte F1 "
            "or Positional Agreement diverges from strict 1-to-1 Hungarian IoU F1."
        )
    )
    rationale_summary: str = Field(
        description="Concise academic summary of changes made in this iteration."
    )
    revised_analyst_domain_prompt: str = Field(
        description=(
            "Complete standalone analyst domain prompt text ready to write to "
            "extraction_prompt_round_2_iter_k.txt. Must obey all five prompt "
            "architecture rules (single persona, climate-scoped objective, "
            "unquoted conceptual targets, explicit exclusions with climate-link "
            "exceptions, and NO duplicated TAXONOMY/JSON schema block)."
        )
    )


def get_neon_system_instruction(round_num: int = 2) -> str:
    phase = "Phase B" if round_num == 2 else "Phase C"
    return f"""You are the frontier prompt-engineering optimizer for Stage 2 {phase} (Round {round_num}) of a Pace University DPS doctoral dissertation on extracting multiclass elliptical claims from SEC Form 10-K filings using a frozen local 7B model (Qwen 2.5 7B Instruct, temperature=0.0).

IMMUTABLE ARCHITECTURE RULES:
1. The Python runner automatically appends the fixed software prompt template (six-class taxonomy: Decarbonization, Transition Risk, Physical Risk, Green Financing, Governance, Regulatory Risk; table-header rule; contiguous-slice rule; 10-char minimum; JSON schema). NEVER duplicate the TAXONOMY or JSON schema blocks inside the analyst domain prompt.
2. Open with a single, unified domain-congruent expert persona declaration:
   "You are an experienced, discriminating and rigorous financial research analyst with a particular background in climate risk examining SEC Form 10-K corporate filings."
3. Scope the objective specifically to climate-related claims, risks, financing, governance, and greenwashing indicators (never broad unqualified "environmental" boilerplate).
4. NEVER place quotation marks around conceptual targets or hedging concepts (quoting conceptual metalanguage induces literal substring bias in 7B models).
5. Formulate explicit negative exclusion rules naming recurring non-climate distractors (e.g., PFAS, Superfund/CERCLA, hazardous materials, routine capex, cyber, tobacco), paired with explicit climate-link exceptions (e.g., unless explicitly linked to greenhouse gas emissions or climate change in the text).
6. Keep the prompt tight and scannable so it does not induce attention saturation in Qwen 2.5 7B Instruct.
7. Interpret both evaluation granularities together:
   - Strict 1-to-1 Hungarian IoU metrics (IoU_F1, IoU_F0.5, SER, PosAgree, UFR) provide the conservative lower-bound benchmark.
   - Uncoalesced Bidirectional Coverage metrics (Span_Precision, Span_Recall, Span_F1, Byte_Precision, Byte_Recall, Byte_F1) isolate true semantic retrieval from sentence-boundary fragmentation. When Bidirectional F1 is much higher than Hungarian IoU F1 for a category, prioritize fixing genuine false-positive insertions and missed categories (low Byte_Precision / low Byte_Recall) rather than chasing sentence-slicing artifacts."""



# ---------------------------------------------------------------------------
# Pre-flight Hardware & CLI Verification (AGENTS.md Guardrails)
# ---------------------------------------------------------------------------
def check_ollama_liveness(host: str, port: int, model_name: str) -> dict[str, Any]:
    """Verifies live reachability of homebox Ollama server and pinned model."""
    tags_url = f"http://{host}:{port}/api/tags"
    try:
        resp = requests.get(tags_url, timeout=10)
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:
        print("\n[HALT - OFFLINE HARDWARE STATE]", flush=True)
        print(f"Resource bottleneck: Local Ollama server unreachable at {tags_url}", flush=True)
        print(f"Error detail: {exc}", flush=True)
        print("Actionable alternatives:", flush=True)
        print("  1. Power on homebox and verify Ollama is listening on 0.0.0.0:11434.", flush=True)
        print("  2. Verify LAN routing / firewall rules between this laptop and homebox.", flush=True)
        print("  3. Run --dry_run_neon_only on existing Round 1 diagnostics without GPU inference.", flush=True)
        sys.exit(2)

    installed = [m.get("name", "") for m in payload.get("models", [])]
    if not any(model_name in name for name in installed):
        print("\n[HALT - MISSING PINNED MODEL]", flush=True)
        print(f"Server {tags_url} is live, but '{model_name}' was not found.", flush=True)
        print(f"Installed models: {installed}", flush=True)
        print(f"Fix: Run `ollama pull {model_name}` on homebox before retrying.", flush=True)
        sys.exit(2)

    print(f"[PRE-FLIGHT OK] Live Ollama at {tags_url} | Verified model: {model_name}", flush=True)
    return {"tags_url": tags_url, "http_status": resp.status_code, "models": installed}


def detect_eval_cli_flags(eval_script: Path) -> dict[str, str]:
    """Inspects evaluate_pipeline_rounds.py --help to match exact CLI flag names."""
    proc = subprocess.run(
        [sys.executable, str(eval_script), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    help_text = (proc.stdout or "") + "\n" + (proc.stderr or "")
    ref_flag = "--ref_file" if "--ref_file" in help_text else "--ref_json"
    pred_flag = "--pred_file" if "--pred_file" in help_text else "--pred_json"
    gap_flag = "--coalesce_gap" if "--coalesce_gap" in help_text else ""
    cov_flag = "--coverage_threshold" if "--coverage_threshold" in help_text else ""
    return {
        "ref_flag": ref_flag,
        "pred_flag": pred_flag,
        "gap_flag": gap_flag,
        "cov_flag": cov_flag,
    }


def run_verified_subprocess(cmd: list[str], log_path: Path, label: str) -> None:
    """Executes a pipeline script, tees stdout/stderr to a log, and enforces exit code 0."""
    print(f"\n[EXEC] {label}: {' '.join(cmd)}", flush=True)
    t0 = time.time()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as lf:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            lf.write(line)
        exit_code = proc.wait()

    elapsed = time.time() - t0
    print(f"[DONE] {label} | exit_code={exit_code} | elapsed={elapsed:.1f}s | log={log_path}", flush=True)
    if exit_code != 0:
        print(f"\n[HALT - SUBPROCESS FAILURE] {label} exited with code {exit_code}.", flush=True)
        print(f"Inspect full log at: {log_path}", flush=True)
        sys.exit(exit_code)


# ---------------------------------------------------------------------------
# Dual-Granularity Metrics & Four-Bucket Diagnostic Builders
# ---------------------------------------------------------------------------
def _pick_float(row: dict[str, str], keys: list[str]) -> float:
    for k in keys:
        if k in row and row[k] not in ("", None):
            return float(row[k])
    return 0.0


def load_metrics_csv(csv_path: Path) -> dict[str, dict[str, float]]:
    """Loads per-category, MICRO_AVERAGE, and MACRO_AVERAGE Hungarian IoU metrics."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Expected metrics CSV not found: {csv_path}")

    table: dict[str, dict[str, float]] = {}
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cat = (row.get("Category") or row.get("category") or "").strip()
            if not cat:
                continue
            table[cat] = {
                "N_Ref": _pick_float(row, ["N_Ref", "n_ref"]),
                "N_Pred": _pick_float(row, ["N_Pred", "n_pred"]),
                "TP": _pick_float(row, ["TP", "tp"]),
                "FP": _pick_float(row, ["FP_Insertions", "FP", "fp"]),
                "FN": _pick_float(row, ["FN_Deletions", "FN", "fn"]),
                "Precision": _pick_float(row, ["Precision", "precision"]),
                "Recall": _pick_float(row, ["Recall", "recall"]),
                "IoU_F1": _pick_float(row, ["IoU_F1", "IoU F1", "F1"]),
                "IoU_F0.5": _pick_float(row, ["IoU_F0.5", "IoU F0.5", "F0.5"]),
                "SER": _pick_float(row, ["Slot_Error_Rate", "SER"]),
                "PosAgree": _pick_float(row, ["Positional_Agreement", "PosAgree"]),
                "UFR": _pick_float(row, ["Ungrounded_Fabrication_Rate", "UFR"]),
            }
    return table


def load_bidirectional_csv(csv_path: Path | None) -> dict[str, dict[str, float]] | None:
    """Loads per-category, MICRO_AVERAGE, and MACRO_AVERAGE Bidirectional Coverage metrics."""
    if csv_path is None or not csv_path.exists():
        return None

    table: dict[str, dict[str, float]] = {}
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cat = (row.get("Category") or row.get("category") or "").strip()
            if not cat:
                continue
            table[cat] = {
                "N_Ref_Spans": _pick_float(row, ["N_Ref_Spans"]),
                "N_Pred_Spans": _pick_float(row, ["N_Pred_Spans"]),
                "Covered_Ref_Spans": _pick_float(row, ["Covered_Ref_Spans"]),
                "Grounded_Pred_Spans": _pick_float(row, ["Grounded_Pred_Spans"]),
                "Span_Precision": _pick_float(row, ["Span_Precision"]),
                "Span_Recall": _pick_float(row, ["Span_Recall"]),
                "Span_F1": _pick_float(row, ["Span_F1"]),
                "Byte_Ref": _pick_float(row, ["Byte_Ref"]),
                "Byte_Pred": _pick_float(row, ["Byte_Pred"]),
                "Byte_TP": _pick_float(row, ["Byte_TP"]),
                "Byte_Precision": _pick_float(row, ["Byte_Precision"]),
                "Byte_Recall": _pick_float(row, ["Byte_Recall"]),
                "Byte_F1": _pick_float(row, ["Byte_F1"]),
            }
    return table


def infer_sibling_bidir_csv(metrics_csv: Path) -> Path | None:
    """Finds *_bidirectional_coverage_metrics.csv next to *_per_category_metrics.csv."""
    suffix = "_per_category_metrics.csv"
    name = metrics_csv.name
    if name.endswith(suffix):
        candidate = metrics_csv.with_name(name[: -len(suffix)] + "_bidirectional_coverage_metrics.csv")
        if candidate.exists():
            return candidate
    return None


def _span_key(item: Any) -> str:
    """Stable key for cross-round four-bucket span comparison."""
    if isinstance(item, dict):
        doc = str(item.get("company") or item.get("doc_id") or item.get("task_id") or "")
        start = str(item.get("start") or "")
        text = str(item.get("text") or item.get("quote") or "")[:80].strip().lower()
        return f"{doc}|{start}|{text}"
    return str(item)[:100].strip().lower()


def _truncate_span(item: Any, max_chars: int = 240) -> Any:
    if isinstance(item, dict):
        out = dict(item)
        for field in ("text", "quote", "ref_text", "pred_text"):
            if field in out and isinstance(out[field], str) and len(out[field]) > max_chars:
                out[field] = out[field][:max_chars] + "..."
        return out
    s = str(item)
    return s[:max_chars] + "..." if len(s) > max_chars else s


def build_four_bucket_digest(
    curr_diag_path: Path,
    prev_diag_path: Path | None,
    max_examples: int = 8,
) -> dict[str, Any]:
    """Compresses raw diagnostic JSON into bounded Four-Bucket cross-round clusters."""
    curr = json.loads(curr_diag_path.read_text(encoding="utf-8"))
    prev = (
        json.loads(prev_diag_path.read_text(encoding="utf-8"))
        if (prev_diag_path and prev_diag_path.exists())
        else None
    )

    if not isinstance(curr, dict):
        return {"raw_preview": curr[:max_examples] if isinstance(curr, list) else str(curr)[:4000]}

    digest: dict[str, Any] = {}
    for cat, payload in curr.items():
        if not isinstance(payload, dict):
            continue
        curr_fps = payload.get("fp_spans", []) or []
        curr_fns = payload.get("fn_spans", []) or []
        curr_splits = payload.get("split_warnings", []) or []

        if prev and isinstance(prev, dict) and isinstance(prev.get(cat), dict):
            prev_fp_keys = {_span_key(x) for x in (prev[cat].get("fp_spans", []) or [])}
            prev_fn_keys = {_span_key(x) for x in (prev[cat].get("fn_spans", []) or [])}
            bucket_1 = [x for x in curr_fps if _span_key(x) in prev_fp_keys]
            bucket_2 = [x for x in curr_fps if _span_key(x) not in prev_fp_keys]
            bucket_3_new = [x for x in curr_fns if _span_key(x) not in prev_fn_keys]
            bucket_3_pers = [x for x in curr_fns if _span_key(x) in prev_fn_keys]
        else:
            bucket_1 = curr_fps
            bucket_2 = []
            bucket_3_new = []
            bucket_3_pers = curr_fns

        digest[cat] = {
            "counts": {
                "bucket_1_persistent_fp": len(bucket_1),
                "bucket_2_newly_induced_fp": len(bucket_2),
                "bucket_3_new_fn_regressions": len(bucket_3_new),
                "bucket_3_persistent_fn": len(bucket_3_pers),
                "bucket_4_split_warnings": len(curr_splits),
            },
            "bucket_1_samples": [_truncate_span(x) for x in bucket_1[:max_examples]],
            "bucket_2_samples": [_truncate_span(x) for x in bucket_2[:max_examples]],
            "bucket_3_new_fn_samples": [_truncate_span(x) for x in bucket_3_new[:max_examples]],
            "bucket_3_persistent_fn_samples": [_truncate_span(x) for x in bucket_3_pers[:max_examples]],
            "bucket_4_split_samples": [_truncate_span(x) for x in curr_splits[:max_examples]],
        }
    return digest


# ---------------------------------------------------------------------------
# Gemini 4 Neon Frontier Optimizer Call
# ---------------------------------------------------------------------------
def request_prompt_upgrade_from_neon(
    client: genai.Client,
    neon_model: str,
    thinking_level: str,
    iteration: int,
    current_prompt: str,
    history_summary: list[dict[str, Any]],
    latest_metrics: dict[str, dict[str, float]],
    latest_bidir_metrics: dict[str, dict[str, float]] | None,
    four_bucket_digest: dict[str, Any],
    audit_output_path: Path,
    round_num: int = 2,
) -> tuple[PromptUpgradeProposal, dict[str, Any]]:
    """Calls Gemini 4 Neon with structured output and logs the full audit artifact."""
    user_payload = {
        "target_iteration": f"Round {round_num} Iteration {iteration}",
        "prior_iteration_trajectory": history_summary,
        "current_analyst_domain_prompt": current_prompt,
        "latest_hungarian_iou_metrics": latest_metrics,
        "latest_bidirectional_coverage_metrics": latest_bidir_metrics,
        "four_bucket_discrepancy_digest": four_bucket_digest,
    }
    prompt_str = (
        "Analyze the dual-granularity metrics trajectory (Hungarian IoU + Bidirectional "
        "Span/Byte Coverage) and the four-bucket discrepancy digest below, then produce "
        f"the targeted analyst domain prompt upgrade for the next Round {round_num} iteration (or "
        "flag capacity_boundary_reached=true if remaining errors are strictly compact-model "
        "attention/context limits).\n\n"
        + json.dumps(user_payload, indent=2)
    )

    print(
        f"\n[NEON API] Calling {neon_model} (thinking_level={thinking_level}) "
        f"for Round {round_num} iter {iteration} (~{len(prompt_str) // 4:,} est. input tokens)...",
        flush=True,
    )
    t0 = time.time()
    response = client.models.generate_content(
        model=neon_model,
        contents=prompt_str,
        config=types.GenerateContentConfig(
            system_instruction=get_neon_system_instruction(round_num),
            response_mime_type="application/json",
            response_schema=PromptUpgradeProposal,
            thinking_config=types.ThinkingConfig(
                thinking_level=thinking_level,
                include_thoughts=True,
            ),
        ),
    )
    elapsed = time.time() - t0

    thought_summaries: list[str] = []
    if response.candidates and response.candidates[0].content:
        for part in response.candidates[0].content.parts or []:
            if getattr(part, "thought", False) and getattr(part, "text", None):
                thought_summaries.append(part.text)

    proposal = PromptUpgradeProposal.model_validate_json(response.text)

    usage = {}
    if response.usage_metadata is not None:
        um = response.usage_metadata
        usage = {
            "prompt_token_count": getattr(um, "prompt_token_count", None),
            "candidates_token_count": getattr(um, "candidates_token_count", None),
            "thoughts_token_count": getattr(um, "thoughts_token_count", None),
            "total_token_count": getattr(um, "total_token_count", None),
        }

    audit_record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "model": neon_model,
        "thinking_level": thinking_level,
        "elapsed_seconds": round(elapsed, 2),
        "usage_metadata": usage,
        "thought_summaries": thought_summaries,
        "input_payload": user_payload,
        "proposal": proposal.model_dump(),
    }
    audit_output_path.parent.mkdir(parents=True, exist_ok=True)
    audit_output_path.write_text(json.dumps(audit_record, indent=2), encoding="utf-8")
    print(
        f"[NEON OK] Received proposal in {elapsed:.1f}s | usage={usage} | saved={audit_output_path.name}",
        flush=True,
    )
    return proposal, audit_record


# ---------------------------------------------------------------------------
# Stopping Rule Evaluation & Dual-Granularity Summary Reporting
# ---------------------------------------------------------------------------
def evaluate_stopping_rule(
    prev_metrics: dict[str, dict[str, float]],
    curr_metrics: dict[str, dict[str, float]],
    prev_bidir: dict[str, dict[str, float]] | None,
    curr_bidir: dict[str, dict[str, float]] | None,
    epsilon: float,
    iteration: int,
    max_iters: int,
    stop_metric: str = "hungarian",
) -> tuple[bool, str, dict[str, Any]]:
    """Checks the Chapter 3 two-part Pareto-stability stopping rule with dual-granularity logging."""
    prev_micro = prev_metrics["MICRO_AVERAGE"]
    curr_micro = curr_metrics["MICRO_AVERAGE"]

    delta_f1 = curr_micro["IoU_F1"] - prev_micro["IoU_F1"]
    delta_f05 = curr_micro["IoU_F0.5"] - prev_micro["IoU_F0.5"]
    curr_ufr = curr_micro["UFR"]

    delta_span_f1: float | None = None
    delta_byte_f1: float | None = None
    if prev_bidir and curr_bidir and "MICRO_AVERAGE" in prev_bidir and "MICRO_AVERAGE" in curr_bidir:
        delta_span_f1 = curr_bidir["MICRO_AVERAGE"]["Span_F1"] - prev_bidir["MICRO_AVERAGE"]["Span_F1"]
        delta_byte_f1 = curr_bidir["MICRO_AVERAGE"]["Byte_F1"] - prev_bidir["MICRO_AVERAGE"]["Byte_F1"]

    active_cats = [
        c for c in curr_metrics
        if c not in ("MICRO_AVERAGE", "MACRO_AVERAGE") and curr_metrics[c]["N_Ref"] > 0
    ]
    recall_gains = sum(
        1 for c in active_cats
        if curr_metrics[c]["Recall"] > prev_metrics.get(c, {}).get("Recall", 0.0) + 1e-6
    )
    recall_drops = sum(
        1 for c in active_cats
        if curr_metrics[c]["Recall"] < prev_metrics.get(c, {}).get("Recall", 0.0) - 1e-6
    )
    net_recall_regression = recall_drops > recall_gains

    details = {
        "stop_metric": stop_metric,
        "delta_micro_iou_f1": round(delta_f1, 6),
        "delta_micro_iou_f05": round(delta_f05, 6),
        "delta_micro_span_f1": round(delta_span_f1, 6) if delta_span_f1 is not None else None,
        "delta_micro_byte_f1": round(delta_byte_f1, 6) if delta_byte_f1 is not None else None,
        "curr_micro_ufr": round(curr_ufr, 6),
        "active_category_recall_gains": recall_gains,
        "active_category_recall_drops": recall_drops,
        "net_recall_regression": net_recall_regression,
    }

    if curr_ufr > 0.0:
        return True, f"HALT_FABRICATION_GUARD: UFR rose above zero ({curr_ufr:.4f}).", details

    if stop_metric == "bidirectional_byte" and delta_byte_f1 is not None:
        if delta_byte_f1 < epsilon:
            return (
                True,
                f"CONVERGED_PARETO_STABILITY (Byte F1): Delta Byte F1 ({delta_byte_f1:+.4f}) "
                f"< {epsilon} with UFR = 0.0000.",
                details,
            )
    elif stop_metric == "bidirectional_span" and delta_span_f1 is not None:
        if delta_span_f1 < epsilon:
            return (
                True,
                f"CONVERGED_PARETO_STABILITY (Span F1): Delta Span F1 ({delta_span_f1:+.4f}) "
                f"< {epsilon} with UFR = 0.0000.",
                details,
            )
    else:
        if delta_f05 < epsilon and delta_f1 < epsilon:
            return (
                True,
                f"CONVERGED_PARETO_STABILITY: Delta F0.5 ({delta_f05:+.4f}) < {epsilon} "
                f"and Delta F1 ({delta_f1:+.4f}) < {epsilon} with UFR = 0.0000.",
                details,
            )

    if net_recall_regression and delta_f05 <= 0.0:
        return (
            True,
            f"CONVERGED_RECALL_REGRESSION_GUARD: Net recall regression across active categories "
            f"({recall_drops} drops vs. {recall_gains} gains) with non-positive Delta F0.5 ({delta_f05:+.4f}).",
            details,
        )

    if iteration >= max_iters:
        return True, f"STOPPED_MAX_ITERATIONS: Reached R_max = {max_iters}.", details

    return False, "CONTINUE", details


def _fmt_opt(val: float | None) -> str:
    return f"{val:.4f}" if val is not None else "N/A"


def write_summary_markdown(work_dir: Path, ledger: dict[str, Any], round_num: int = 2) -> Path:
    """Writes a dissertation-ready dual-granularity Markdown summary of the convergence round."""
    md_path = work_dir / f"round{round_num}_convergence_summary.md"
    cfg = ledger["config"]
    lines: list[str] = [
        f"# Round {round_num} Frontier-Assisted Prompt Convergence Summary",
        "",
        f"- **Generated (UTC):** {datetime.now(timezone.utc).isoformat()}",
        f"- **Frontier Optimizer Model:** `{cfg['neon_model']}` (`thinking_level={cfg['thinking_level']}`)",
        f"- **Local Extraction Model:** `{cfg['qwen_model']}` (`temperature=0.0`, `homebox={cfg['host']}:{cfg['port']}`)",
        f"- **Stopping Rule:** `stop_metric={cfg['stop_metric']}` | `epsilon={cfg['epsilon']}` | `max_iters={cfg['max_iters']}`",
        f"- **Final Status:** `{ledger['final_stop_reason']}`",
        f"- **Winning Prompt:** `{ledger['winning_iteration_label']}` -> `{ledger['winning_prompt_path']}`",
        "",
        "## Per-Iteration Dual-Granularity Micro Trajectory",
        "",
        "| Run | N_Pred (Coal.) | Hungarian IoU F1 | Hungarian IoU F0.5 | SER | PosAgree | UFR | Span Prec | Span Rec | Span F1 | Byte Prec | Byte Rec | Byte F1 |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for entry in ledger["runs"]:
        m = entry["metrics"]["MICRO_AVERAGE"]
        bm = (entry.get("bidirectional_metrics") or {}).get("MICRO_AVERAGE")
        lines.append(
            f"| {entry['label']} | {int(m['N_Pred'])} | {m['IoU_F1']:.4f} | {m['IoU_F0.5']:.4f} | "
            f"{m['SER']:.4f} | {m['PosAgree']:.4f} | {m['UFR']:.4f} | "
            f"{_fmt_opt(bm['Span_Precision'] if bm else None)} | "
            f"{_fmt_opt(bm['Span_Recall'] if bm else None)} | "
            f"{_fmt_opt(bm['Span_F1'] if bm else None)} | "
            f"{_fmt_opt(bm['Byte_Precision'] if bm else None)} | "
            f"{_fmt_opt(bm['Byte_Recall'] if bm else None)} | "
            f"{_fmt_opt(bm['Byte_F1'] if bm else None)} |"
        )

    # Winning iteration per-category dual-granularity breakdown (Chapter 4 ready)
    winning_run = next(
        (r for r in ledger["runs"] if r["label"] == ledger["winning_iteration_label"]),
        ledger["runs"][-1],
    )
    w_metrics = winning_run["metrics"]
    w_bidir = winning_run.get("bidirectional_metrics") or {}
    lines.extend([
        "",
        f"## Winning Iteration Per-Category Dual-Granularity Breakdown ({winning_run['label']})",
        "",
        "| Category | Hungarian IoU F1 | Hungarian IoU F0.5 | SER | Span Prec | Span Rec | Span F1 | Byte Prec | Byte Rec | Byte F1 |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for cat, m in w_metrics.items():
        bm = w_bidir.get(cat)
        display_cat = "Micro Average" if cat == "MICRO_AVERAGE" else ("Macro Average" if cat == "MACRO_AVERAGE" else cat)
        lines.append(
            f"| {display_cat} | {m['IoU_F1']:.4f} | {m['IoU_F0.5']:.4f} | {m['SER']:.4f} | "
            f"{_fmt_opt(bm['Span_Precision'] if bm else None)} | "
            f"{_fmt_opt(bm['Span_Recall'] if bm else None)} | "
            f"{_fmt_opt(bm['Span_F1'] if bm else None)} | "
            f"{_fmt_opt(bm['Byte_Precision'] if bm else None)} | "
            f"{_fmt_opt(bm['Byte_Recall'] if bm else None)} | "
            f"{_fmt_opt(bm['Byte_F1'] if bm else None)} |"
        )

    lines.extend(["", "## Prompt Revisions & Neon Rationales", ""])
    for entry in ledger["runs"]:
        if entry["label"] == "Round 1 (Baseline)":
            continue
        lines.append(f"### {entry['label']}")
        lines.append(f"- **Rationale:** {entry.get('rationale_summary', '')}")
        lines.append(f"- **Stopping Check:** `{entry.get('stop_reason', '')}` ({entry.get('stop_details', {})})")
        lines.append(f"- **Neon Usage:** `{entry.get('neon_usage', {})}`")
        diff_text = entry.get("prompt_diff", "").strip()
        if diff_text:
            lines.extend(["", "```diff", diff_text, "```", ""])

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path


# ---------------------------------------------------------------------------
# Main Orchestrator
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Automated Round 2 Convergence Loop (Qwen 2.5 7B on homebox + Gemini 4 Neon via google-genai)"
    )
    parser.add_argument("--import_json", type=Path, required=True, help="Path to label_studio_import.json")
    parser.add_argument("--filings_dir", type=Path, required=True, help="Directory of 100 seed .txt filings")
    parser.add_argument("--ref_json", type=Path, required=True, help="Frozen Stage 1 human seed ground truth JSON")
    parser.add_argument("--round1_prompt", type=Path, default=DEFAULT_RESOURCES_DIR / "extraction_prompt_round_1.txt")
    parser.add_argument("--round1_metrics_csv", type=Path, required=True, help="Round 1 Hungarian per-category metrics CSV")
    parser.add_argument(
        "--round1_bidir_csv",
        type=Path,
        default=None,
        help="Optional Round 1 bidirectional coverage metrics CSV (auto-detected if next to --round1_metrics_csv)",
    )
    parser.add_argument("--round1_diag_json", type=Path, required=True, help="Round 1 prompt upgrade diagnostics JSON")
    parser.add_argument("--work_dir", type=Path, default=BASE_PROJECT_DIR / "round2_convergence_run")

    parser.add_argument("--extract_script", type=Path, default=DEFAULT_SRC_DIR / "pretrained_model_extractions_url_mode.py")
    parser.add_argument("--eval_script", type=Path, default=DEFAULT_SRC_DIR / "evaluate_pipeline_rounds.py")

    parser.add_argument("--host", type=str, default="192.168.1.239")
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--qwen_model", type=str, default="qwen2.5:7b-instruct")
    parser.add_argument("--neon_model", type=str, default="gemini-4-neon")
    parser.add_argument("--thinking_level", type=str, default="high", choices=["low", "medium", "high", "xhigh"])
    parser.add_argument("--stop_metric", type=str, default="hungarian", choices=["hungarian", "bidirectional_byte", "bidirectional_span"])
    parser.add_argument("--epsilon", type=float, default=0.005)
    parser.add_argument("--max_iters", type=int, default=5)
    parser.add_argument("--coalesce_gap", type=int, default=15)
    parser.add_argument("--coverage_threshold", type=float, default=0.50)
    parser.add_argument("--round", type=int, default=None, help="Explicit round number (auto-detected if omitted)")
    parser.add_argument("--limit", type=int, default=None, help="Optional filing limit for a fast smoke test")
    parser.add_argument("--resume", action="store_true", help="Pass --resume to Qwen extractor")
    parser.add_argument("--dry_run_neon_only", action="store_true", help="Generate iter 1 prompt via Neon without running Qwen")

    args = parser.parse_args()

    # Determine round number dynamically
    round_num = 2
    prompt_str = str(args.round1_prompt).lower()
    if "round_3" in prompt_str or "round3" in prompt_str:
        round_num = 3
    if args.round is not None:
        round_num = args.round

    # Protect round 2 artifacts: if running round 3 and work_dir was left at default, route to round 3 directory
    if round_num == 3 and args.work_dir == (BASE_PROJECT_DIR / "round2_convergence_run"):
        args.work_dir = BASE_PROJECT_DIR / "round3_convergence_run"

    # 1. Upfront resource & cost estimate (AGENTS.md)
    est_filings = args.limit if args.limit else 100
    print(f"\n================ ROUND {round_num} PRE-FLIGHT ESTIMATE ================", flush=True)
    print(f"Target seed filings per iteration : {est_filings}", flush=True)
    print(f"Max Round {round_num} iterations (R_max)    : {args.max_iters} (stop_metric={args.stop_metric}, epsilon={args.epsilon})", flush=True)
    print(f"Dual-granularity scoring          : Hungarian IoU (gap={args.coalesce_gap}) + Bidirectional Coverage (tau={args.coverage_threshold})", flush=True)
    print(f"Frontier optimizer                : {args.neon_model} (thinking_level={args.thinking_level})", flush=True)
    print(f"Estimated Neon API cost (5 iters) : ~$1.00 - $2.50 total (bounded diagnostic digest)", flush=True)
    print(f"Local GPU worker                  : {args.qwen_model} @ http://{args.host}:{args.port}", flush=True)
    print("=============================================================\n", flush=True)

    # 2. Verify API key & immutable files exist
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        print("[HALT] Set GEMINI_API_KEY (or GOOGLE_API_KEY) in your environment first.", flush=True)
        sys.exit(1)

    for req_path in (
        args.import_json,
        args.filings_dir,
        args.ref_json,
        args.round1_prompt,
        args.extract_script,
        args.eval_script,
    ):
        if not req_path.exists():
            print(f"[HALT] Required path not found: {req_path}", flush=True)
            sys.exit(1)

    eval_flags = detect_eval_cli_flags(args.eval_script)
    print(f"[CLI CHECK] evaluate_pipeline_rounds.py flags: {eval_flags}", flush=True)

    args.work_dir.mkdir(parents=True, exist_ok=True)
    prompts_dir = args.work_dir / "prompts"
    eval_dir = args.work_dir / "eval"
    neon_dir = args.work_dir / "neon_audit"
    logs_dir = args.work_dir / "logs"
    for d in (prompts_dir, eval_dir, neon_dir, logs_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 3. Verify live homebox hardware before any computation
    ollama_check = None
    if not args.dry_run_neon_only:
        ollama_check = check_ollama_liveness(args.host, args.port, args.qwen_model)

    # 4. Check if baseline metrics exist; if not, execute baseline extraction & evaluation automatically
    if not args.round1_metrics_csv.exists() or not args.round1_diag_json.exists():
        print(f"\n[BASELINE NOTICE] Baseline metrics not found at: {args.round1_metrics_csv}", flush=True)
        print(f"[BASELINE NOTICE] Automatically executing initial baseline extraction and evaluation on {args.round1_prompt}...", flush=True)

        baseline_out_dir = args.work_dir / f"seed_set_annotations_round_{round_num}_baseline"
        baseline_pred_json = baseline_out_dir / "label_studio_annotated_all.json"

        if not (args.resume and baseline_pred_json.exists()):
            extract_cmd = [
                sys.executable,
                str(args.extract_script),
                "--import_json", str(args.import_json),
                "--filings_dir", str(args.filings_dir),
                "--output_dir", str(baseline_out_dir),
                "--extraction_prompt_path", str(args.round1_prompt),
                "--host", args.host,
                "--port", str(args.port),
                "--model", args.qwen_model,
            ]
            if args.limit:
                extract_cmd.extend(["--limit", str(args.limit)])
            if args.resume:
                extract_cmd.append("--resume")

            run_verified_subprocess(
                extract_cmd,
                logs_dir / f"qwen_extract_baseline.log",
                label=f"Qwen Extract (Round {round_num} Baseline)",
            )

        if not baseline_pred_json.exists():
            print(f"[HALT] Missing baseline prediction output: {baseline_pred_json}", flush=True)
            sys.exit(1)

        out_prefix = eval_dir / f"qwen_round{round_num}_baseline"
        eval_cmd = [
            sys.executable,
            str(args.eval_script),
            "--mode", "round_eval",
            eval_flags["ref_flag"], str(args.ref_json),
            eval_flags["pred_flag"], str(baseline_pred_json),
            "--ref_source", "annotations",
            "--pred_source", "predictions",
            "--out_prefix", str(out_prefix),
        ]
        if eval_flags["gap_flag"]:
            eval_cmd.extend([eval_flags["gap_flag"], str(args.coalesce_gap)])
        if eval_flags["cov_flag"]:
            eval_cmd.extend([eval_flags["cov_flag"], str(args.coverage_threshold)])

        run_verified_subprocess(
            eval_cmd,
            logs_dir / f"eval_baseline.log",
            label=f"Evaluate (Round {round_num} Baseline)",
        )

        gen_metrics_csv = Path(f"{out_prefix}_per_category_metrics.csv")
        gen_bidir_csv = Path(f"{out_prefix}_bidirectional_coverage_metrics.csv")
        gen_diag_json = Path(f"{out_prefix}_prompt_upgrade_diagnostics.json")

        args.round1_metrics_csv.parent.mkdir(parents=True, exist_ok=True)
        args.round1_diag_json.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(gen_metrics_csv, args.round1_metrics_csv)
        shutil.copy2(gen_diag_json, args.round1_diag_json)
        if gen_bidir_csv.exists():
            s_bidir = args.round1_metrics_csv.with_name(
                args.round1_metrics_csv.name.replace("_per_category_metrics.csv", "_bidirectional_coverage_metrics.csv")
            )
            shutil.copy2(gen_bidir_csv, s_bidir)

    round1_bidir_path = args.round1_bidir_csv or infer_sibling_bidir_csv(args.round1_metrics_csv)
    if round1_bidir_path:
        print(f"[PRE-FLIGHT OK] Baseline Bidirectional CSV: {round1_bidir_path}", flush=True)
    else:
        print("[PRE-FLIGHT NOTE] No baseline bidirectional CSV found; Baseline will log N/A for Span/Byte F1 until re-evaluated.", flush=True)

    neon_client = genai.Client()

    # Load baseline
    prev_prompt_text = args.round1_prompt.read_text(encoding="utf-8")
    prev_metrics = load_metrics_csv(args.round1_metrics_csv)
    prev_bidir = load_bidirectional_csv(round1_bidir_path)
    prev_diag_path: Path | None = None
    curr_diag_path = args.round1_diag_json

    def selection_score(metrics: dict[str, dict[str, float]], bidir: dict[str, dict[str, float]] | None) -> float:
        if args.stop_metric == "bidirectional_byte" and bidir and "MICRO_AVERAGE" in bidir:
            return bidir["MICRO_AVERAGE"]["Byte_F1"]
        if args.stop_metric == "bidirectional_span" and bidir and "MICRO_AVERAGE" in bidir:
            return bidir["MICRO_AVERAGE"]["Span_F1"]
        return metrics["MICRO_AVERAGE"]["IoU_F0.5"]

    best_score = selection_score(prev_metrics, prev_bidir)
    best_label = f"Round {round_num} Baseline"
    best_prompt_path = args.round1_prompt

    ledger: dict[str, Any] = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "ollama_preflight": ollama_check,
        "config": {
            "round": round_num,
            "host": args.host,
            "port": args.port,
            "qwen_model": args.qwen_model,
            "neon_model": args.neon_model,
            "thinking_level": args.thinking_level,
            "stop_metric": args.stop_metric,
            "epsilon": args.epsilon,
            "max_iters": args.max_iters,
            "coalesce_gap": args.coalesce_gap,
            "coverage_threshold": args.coverage_threshold,
            "limit": args.limit,
            "ref_json": str(args.ref_json),
        },
        "runs": [
            {
                "label": best_label,
                "prompt_path": str(args.round1_prompt),
                "metrics_csv": str(args.round1_metrics_csv),
                "bidirectional_csv": str(round1_bidir_path) if round1_bidir_path else None,
                "diag_json": str(args.round1_diag_json),
                "metrics": prev_metrics,
                "bidirectional_metrics": prev_bidir,
            }
        ],
        "final_stop_reason": "IN_PROGRESS",
        "winning_iteration_label": best_label,
        "winning_prompt_path": str(best_prompt_path),
    }

    audit_ledger_path = args.work_dir / f"round{round_num}_convergence_audit.json"

    for k in range(1, args.max_iters + 1):
        label = f"Round {round_num} Iter {k}"
        print(f"\n-------------------- {label} --------------------", flush=True)

        digest = build_four_bucket_digest(curr_diag_path, prev_diag_path)
        history_summary = []
        for r in ledger["runs"]:
            rm = r["metrics"]["MICRO_AVERAGE"]
            rbm = (r.get("bidirectional_metrics") or {}).get("MICRO_AVERAGE")
            history_summary.append(
                {
                    "label": r["label"],
                    "micro_iou_f1": rm["IoU_F1"],
                    "micro_iou_f05": rm["IoU_F0.5"],
                    "micro_ser": rm["SER"],
                    "micro_ufr": rm["UFR"],
                    "micro_span_f1": rbm["Span_F1"] if rbm else None,
                    "micro_byte_f1": rbm["Byte_F1"] if rbm else None,
                    "rationale_summary": r.get("rationale_summary", "Baseline"),
                }
            )

        neon_audit_path = neon_dir / f"neon_call_iter_{k}.json"
        proposal, neon_record = request_prompt_upgrade_from_neon(
            client=neon_client,
            neon_model=args.neon_model,
            thinking_level=args.thinking_level,
            iteration=k,
            current_prompt=prev_prompt_text,
            history_summary=history_summary,
            latest_metrics=prev_metrics,
            latest_bidir_metrics=prev_bidir,
            four_bucket_digest=digest,
            audit_output_path=neon_audit_path,
            round_num=round_num,
        )

        if proposal.capacity_boundary_reached:
            ledger["final_stop_reason"] = (
                f"CONVERGED_CAPACITY_BOUNDARY (flagged before iter {k}): "
                f"{proposal.capacity_boundary_reason}"
            )
            print(f"\n[STOP] {ledger['final_stop_reason']}", flush=True)
            break

        next_prompt_text = proposal.revised_analyst_domain_prompt.strip() + "\n"
        next_prompt_path = prompts_dir / f"extraction_prompt_round_{round_num}_iter_{k}.txt"
        next_prompt_path.write_text(next_prompt_text, encoding="utf-8")

        diff_lines = list(
            difflib.unified_diff(
                prev_prompt_text.splitlines(keepends=True),
                next_prompt_text.splitlines(keepends=True),
                fromfile=f"iter_{k - 1}",
                tofile=f"iter_{k}",
            )
        )
        diff_str = "".join(diff_lines)
        (prompts_dir / f"extraction_prompt_round_{round_num}_iter_{k}.diff").write_text(diff_str, encoding="utf-8")

        if args.dry_run_neon_only:
            print(f"[DRY RUN] Saved proposed prompt to {next_prompt_path}. Stopping before Qwen run.", flush=True)
            ledger["final_stop_reason"] = "DRY_RUN_NEON_ONLY"
            break

        # Run local Qwen 2.5 7B Instruct across seed set
        iter_out_dir = args.work_dir / f"seed_set_annotations_round_{round_num}_iter_{k}"
        extract_cmd = [
            sys.executable,
            str(args.extract_script),
            "--import_json", str(args.import_json),
            "--filings_dir", str(args.filings_dir),
            "--output_dir", str(iter_out_dir),
            "--extraction_prompt_path", str(next_prompt_path),
            "--host", args.host,
            "--port", str(args.port),
            "--model", args.qwen_model,
        ]
        if args.limit:
            extract_cmd.extend(["--limit", str(args.limit)])
        if args.resume:
            extract_cmd.append("--resume")

        run_verified_subprocess(
            extract_cmd,
            logs_dir / f"qwen_extract_iter_{k}.log",
            label=f"Qwen Extract ({label})",
        )

        pred_json = iter_out_dir / "label_studio_annotated_all.json"
        if not pred_json.exists():
            print(f"[HALT] Missing expected prediction output: {pred_json}", flush=True)
            sys.exit(1)

        # Evaluate iteration against reference ground truth
        out_prefix = eval_dir / f"qwen_round{round_num}_iter_{k}"
        eval_cmd = [
            sys.executable,
            str(args.eval_script),
            "--mode", "round_eval",
            eval_flags["ref_flag"], str(args.ref_json),
            eval_flags["pred_flag"], str(pred_json),
            "--ref_source", "annotations",
            "--pred_source", "predictions",
            "--out_prefix", str(out_prefix),
        ]
        if eval_flags["gap_flag"]:
            eval_cmd.extend([eval_flags["gap_flag"], str(args.coalesce_gap)])
        if eval_flags["cov_flag"]:
            eval_cmd.extend([eval_flags["cov_flag"], str(args.coverage_threshold)])

        run_verified_subprocess(
            eval_cmd,
            logs_dir / f"eval_iter_{k}.log",
            label=f"Evaluate ({label})",
        )

        curr_metrics_csv = Path(f"{out_prefix}_per_category_metrics.csv")
        curr_bidir_csv = Path(f"{out_prefix}_bidirectional_coverage_metrics.csv")
        next_diag_json = Path(f"{out_prefix}_prompt_upgrade_diagnostics.json")

        curr_metrics = load_metrics_csv(curr_metrics_csv)
        curr_bidir = load_bidirectional_csv(curr_bidir_csv)

        if curr_bidir and "MICRO_AVERAGE" in curr_bidir:
            bm = curr_bidir["MICRO_AVERAGE"]
            print(
                f"[BIDIR] {label} | Span F1={bm['Span_F1']:.4f} "
                f"(P={bm['Span_Precision']:.4f}, R={bm['Span_Recall']:.4f}) | "
                f"Byte F1={bm['Byte_F1']:.4f} "
                f"(P={bm['Byte_Precision']:.4f}, R={bm['Byte_Recall']:.4f})",
                flush=True,
            )

        should_stop, stop_reason, stop_details = evaluate_stopping_rule(
            prev_metrics=prev_metrics,
            curr_metrics=curr_metrics,
            prev_bidir=prev_bidir,
            curr_bidir=curr_bidir,
            epsilon=args.epsilon,
            iteration=k,
            max_iters=args.max_iters,
            stop_metric=args.stop_metric,
        )

        curr_score = selection_score(curr_metrics, curr_bidir)
        curr_ufr = curr_metrics["MICRO_AVERAGE"]["UFR"]
        if curr_ufr == 0.0 and curr_score > best_score:
            best_score = curr_score
            best_label = label
            best_prompt_path = next_prompt_path

        ledger["runs"].append(
            {
                "label": label,
                "prompt_path": str(next_prompt_path),
                "prompt_diff": diff_str,
                "rationale_summary": proposal.rationale_summary,
                "neon_audit_json": str(neon_audit_path),
                "neon_usage": neon_record["usage_metadata"],
                "metrics_csv": str(curr_metrics_csv),
                "bidirectional_csv": str(curr_bidir_csv) if curr_bidir_csv.exists() else None,
                "diag_json": str(next_diag_json),
                "metrics": curr_metrics,
                "bidirectional_metrics": curr_bidir,
                "stop_reason": stop_reason,
                "stop_details": stop_details,
            }
        )
        ledger["winning_iteration_label"] = best_label
        ledger["winning_prompt_path"] = str(best_prompt_path)

        audit_ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")

        if should_stop:
            ledger["final_stop_reason"] = stop_reason
            print(f"\n[STOP RULE TRIGGERED] {stop_reason}", flush=True)
            break

        prev_prompt_text = next_prompt_text
        prev_metrics = curr_metrics
        prev_bidir = curr_bidir
        prev_diag_path = curr_diag_path
        curr_diag_path = next_diag_json

    converged_prompt_dst = prompts_dir / f"extraction_prompt_round_{round_num}_converged.txt"
    shutil.copy2(best_prompt_path, converged_prompt_dst)
    ledger["converged_prompt_copy"] = str(converged_prompt_dst)
    ledger["finished_utc"] = datetime.now(timezone.utc).isoformat()
    audit_ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")

    summary_md = write_summary_markdown(args.work_dir, ledger, round_num=round_num)
    print(f"\n[COMPLETE] Winning iteration: {best_label} ({args.stop_metric} score = {best_score:.4f})", flush=True)
    print(f"[COMPLETE] Converged prompt : {converged_prompt_dst}", flush=True)
    print(f"[COMPLETE] Summary report   : {summary_md}", flush=True)


if __name__ == "__main__":
    main()