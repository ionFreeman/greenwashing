#!/usr/bin/env python3
"""
evaluate_pipeline_rounds.py

Multi-Stage Evaluation, Prompt-Upgrade Diagnostic, Regex Guidance, and 2,478-Document
Reconciliation Suite for the GreenwashingTriples Dissertation Pipeline.
"""

import argparse
import csv
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import linear_sum_assignment

# Ensure src directory is in sys.path for asv_codec import
_src_dir = str(Path(__file__).resolve().parent)
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

try:
    import asv_codec
except ImportError:
    asv_codec = None

CATEGORIES = [
    "Decarbonization",
    "Transition Risk",
    "Physical Risk",
    "Green Financing",
    "Governance",
    "Regulatory Risk",
]

STOPWORDS = {
    "the", "and", "of", "to", "in", "a", "for", "with", "on", "as", "by", "that",
    "or", "our", "we", "are", "is", "be", "from", "at", "an", "this", "which",
    "may", "can", "have", "has", "had", "such", "its", "their", "other", "these",
    "including", "also", "any", "all", "more", "into", "over", "under", "between"
}

ACCESSION_LAX_PATTERN = re.compile(r"(?<!\d)\d{10}-\d{2}-\d{6}(?!\d)")


def get_task_accession(task: dict) -> str:
    """Extract SEC accession number if present in task metadata."""
    if not isinstance(task, dict):
        return ""
    data = task.get("data", {})
    if not isinstance(data, dict):
        return ""

    for field in ("accession", "accession_number", "accession_no"):
        val = data.get(field)
        if val:
            val_str = str(val).strip()
            if not val_str:
                continue
            m = ACCESSION_LAX_PATTERN.search(val_str)
            if m:
                return m.group(0)
            return val_str

    for field in ("filename", "file_name", "source_file", "document_id", "text"):
        val = data.get(field)
        if val and isinstance(val, str):
            if field == "text":
                val_trimmed = val.strip()
                if (
                    val_trimmed.startswith("http://")
                    or val_trimmed.startswith("https://")
                    or val_trimmed.startswith("/")
                    or val_trimmed.startswith("./")
                    or val_trimmed.startswith("../")
                    or val_trimmed.endswith(".txt")
                    or val_trimmed.endswith(".htm")
                    or val_trimmed.endswith(".html")
                    or len(val_trimmed) < 500
                ):
                    m = ACCESSION_LAX_PATTERN.search(val_trimmed)
                    if m:
                        return m.group(0)
            else:
                m = ACCESSION_LAX_PATTERN.search(val)
                if m:
                    return m.group(0)
    return ""


def get_task_join_key(task: dict, fallback_idx: int) -> str:
    """
    Resolve a normalized filing join key in strict priority order:
    (a) SEC accession number from data["accession"] etc., or regex-extracted from filenames/paths.
    (b) Filename stem from data["filename"], data["file_name"], or data["source_file"].
    (c) f"{company_name}::{filing_period}" when data.get("filing_period") is non-empty.
    (d) data["company_name"] fallback (preserving 100% backward compatibility with seed set).
    """
    if not isinstance(task, dict):
        return f"doc_{fallback_idx}"
    data = task.get("data", {})
    if not isinstance(data, dict):
        return f"doc_{fallback_idx}"

    # (a) Accession (with CIK disambiguation when both are present)
    acc = get_task_accession(task)
    cik = str(data.get("cik", "")).strip()
    if acc and cik:
        return f"{acc}::{cik}"
    if acc:
        return acc

    # (b) Filename stem
    for field in ("filename", "file_name", "source_file"):
        val = data.get(field)
        if val and isinstance(val, str) and val.strip():
            stem = Path(val.strip()).stem
            if stem:
                return stem

    # (c) company_name::filing_period
    company_name = str(data.get("company_name", "")).strip()
    filing_period = str(data.get("filing_period", "")).strip()
    if filing_period:
        base_name = company_name if company_name else f"doc_{fallback_idx}"
        return f"{base_name}::{filing_period}"

    # (d) company_name fallback
    if company_name:
        return company_name

    return f"doc_{fallback_idx}"


def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping and adjacent intervals into sorted disjoint intervals."""
    valid = [(s, e) for s, e in intervals if e > s]
    if not valid:
        return []
    valid.sort(key=lambda x: (x[0], x[1]))
    merged = [valid[0]]
    for cur_s, cur_e in valid[1:]:
        prev_s, prev_e = merged[-1]
        if cur_s <= prev_e:
            merged[-1] = (prev_s, max(prev_e, cur_e))
        else:
            merged.append((cur_s, cur_e))
    return merged


def total_interval_bytes(intervals: list[tuple[int, int]]) -> int:
    """Compute total byte count of disjoint intervals."""
    return sum(e - s for s, e in intervals)


def intersect_interval_lists(
    list_a: list[tuple[int, int]], list_b: list[tuple[int, int]]
) -> list[tuple[int, int]]:
    """Compute intersection of two sorted disjoint interval lists."""
    intersections = []
    i = 0
    j = 0
    len_a = len(list_a)
    len_b = len(list_b)
    while i < len_a and j < len_b:
        s_a, e_a = list_a[i]
        s_b, e_b = list_b[j]
        start = max(s_a, s_b)
        end = min(e_a, e_b)
        if start < end:
            intersections.append((start, end))
        if e_a < e_b:
            i += 1
        else:
            j += 1
    return intersections


def interval_coverage_bytes(start: int, end: int, merged_target_intervals: list[tuple[int, int]]) -> int:
    """Compute byte overlap of [start, end) with a list of sorted disjoint intervals."""
    if end <= start or not merged_target_intervals:
        return 0
    overlap = 0
    for ts, te in merged_target_intervals:
        if te <= start:
            continue
        if ts >= end:
            break
        inter_s = max(start, ts)
        inter_e = min(end, te)
        if inter_e > inter_s:
            overlap += (inter_e - inter_s)
    return overlap


def load_tasks_from_json_or_asv(file_path: str) -> list[dict]:
    p = Path(file_path)
    if p.suffix.lower() == ".asv":
        if asv_codec is None:
            raise RuntimeError("asv_codec.py must be in the Python path to load .asv files.")
        asv_bytes = p.read_bytes()
        objs = asv_codec.loads_asv_objects(asv_bytes)
        return asv_codec.asv_objects_to_label_studio(objs, populate_both=True)
    with open(p, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def extract_spans_from_task(task: dict, source: str = "auto") -> list[dict]:
    if not isinstance(task, dict):
        return []

    def _get_results_from_list(items: Any) -> list:
        if isinstance(items, list) and items and isinstance(items[0], dict):
            res = items[0].get("result")
            if isinstance(res, list):
                return res
        return []

    results = []
    if source == "annotations":
        results = _get_results_from_list(task.get("annotations"))
    elif source == "predictions":
        results = _get_results_from_list(task.get("predictions"))
    else:
        results = _get_results_from_list(task.get("annotations"))
        if not results:
            results = _get_results_from_list(task.get("predictions"))

    spans = []
    for item in results:
        if not isinstance(item, dict):
            continue
        if item.get("type") == "labels" and item.get("from_name") == "claim_type":
            val = item.get("value") or {}
            start = int(val.get("start") or 0)
            end = int(val.get("end") or 0)
            text = str(val.get("text") or "").strip()
            labels = list(val.get("labels") or [])
            ungrounded = (start == 0 and end == 0 and len(text) > 0)
            spans.append({
                "id": item.get("id", ""),
                "start": start,
                "end": end,
                "text": text,
                "labels": labels,
                "ungrounded": ungrounded,
            })
    return spans


def coalesce_adjacent_spans(spans: list[dict], max_gap: int = 15) -> list[dict]:
    if not spans or max_gap < 0:
        return spans
    sorted_spans = sorted(spans, key=lambda s: (s["start"], s["end"]))
    merged = []
    for sp in sorted_spans:
        if sp.get("ungrounded"):
            merged.append(dict(sp))
            continue
        if not merged or merged[-1].get("ungrounded"):
            merged.append(dict(sp))
            continue
        prev = merged[-1]
        if sp["start"] <= prev["end"] + max_gap:
            gap = sp["start"] - prev["end"]
            if gap > 0:
                prev["text"] = prev["text"] + (" " * gap) + sp["text"]
            prev["end"] = max(prev["end"], sp["end"])
            prev["labels"] = list(dict.fromkeys(prev["labels"] + sp["labels"]))
        else:
            merged.append(dict(sp))
    return merged


def byte_iou(span_a: dict, span_b: dict) -> float:
    if span_a.get("ungrounded") or span_b.get("ungrounded"):
        return 0.0
    s1, e1 = span_a["start"], span_a["end"]
    s2, e2 = span_b["start"], span_b["end"]
    if e1 <= s1 or e2 <= s2:
        return 0.0
    inter = max(0, min(e1, e2) - max(s1, s2))
    if inter == 0:
        return 0.0
    union = max(e1, e2) - min(s1, s2)
    return inter / union if union > 0 else 0.0


def positional_dissimilarity(span_a: dict, span_b: dict) -> float:
    if span_a.get("ungrounded") or span_b.get("ungrounded"):
        return 1.0
    s1, e1 = span_a["start"], span_a["end"]
    s2, e2 = span_b["start"], span_b["end"]
    len1 = max(1, e1 - s1)
    len2 = max(1, e2 - s2)
    if max(0, min(e1, e2) - max(s1, s2)) == 0:
        return 1.0
    ratio = (abs(s1 - s2) + abs(e1 - e2)) / float(len1 + len2)
    return min(1.0, ratio * ratio)


def match_category_spans_for_doc(
    ref_spans: list[dict],
    pred_spans: list[dict],
    iou_threshold: float = 0.50,
) -> dict[str, Any]:
    n_ref = len(ref_spans)
    n_pred = len(pred_spans)

    if n_ref == 0 and n_pred == 0:
        return {
            "tp": 0, "fp": 0, "fn": 0, "ungrounded": 0,
            "pos_agreements": [],
            "tp_pairs": [], "fp_spans": [], "fn_spans": [], "split_warnings": []
        }

    ungrounded_count = sum(1 for p in pred_spans if p.get("ungrounded"))
    matched_ref = set()
    matched_pred = set()
    tp_pairs = []
    pos_agreements = []

    if n_ref > 0 and n_pred > 0:
        iou_matrix = np.zeros((n_ref, n_pred), dtype=float)
        for i, r in enumerate(ref_spans):
            for j, p in enumerate(pred_spans):
                iou_matrix[i, j] = byte_iou(r, p)

        row_ind, col_ind = linear_sum_assignment(-iou_matrix)
        for i, j in zip(row_ind, col_ind):
            if iou_matrix[i, j] >= iou_threshold:
                matched_ref.add(i)
                matched_pred.add(j)
                d_pos = positional_dissimilarity(ref_spans[i], pred_spans[j])
                pos_agreements.append(1.0 - d_pos)
                tp_pairs.append((ref_spans[i], pred_spans[j], float(iou_matrix[i, j]), 1.0 - d_pos))

    split_warnings = []
    for i, r in enumerate(ref_spans):
        if i not in matched_ref:
            overlapping_preds = [
                p for j, p in enumerate(pred_spans)
                if j not in matched_pred and byte_iou(r, p) > 0.05
            ]
            if len(overlapping_preds) >= 2:
                split_warnings.append({
                    "ref_span": r,
                    "pred_fragments": overlapping_preds
                })

    fp_spans = [p for j, p in enumerate(pred_spans) if j not in matched_pred]
    fn_spans = [r for i, r in enumerate(ref_spans) if i not in matched_ref]

    return {
        "tp": len(tp_pairs),
        "fp": len(fp_spans),
        "fn": len(fn_spans),
        "ungrounded": ungrounded_count,
        "pos_agreements": pos_agreements,
        "tp_pairs": tp_pairs,
        "fp_spans": fp_spans,
        "fn_spans": fn_spans,
        "split_warnings": split_warnings,
    }


def compute_metrics_from_counts(
    tp: int, fp: int, fn: int, ungrounded: int, pos_agreements: list[float]
) -> dict[str, float]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    f05 = (1.25 * precision * recall) / (0.25 * precision + recall) if (0.25 * precision + recall) > 0 else 0.0
    n_ref = tp + fn
    ser = (fn + fp) / n_ref if n_ref > 0 else (float(fp) if fp > 0 else 0.0)
    total_pred = tp + fp
    ufr = ungrounded / total_pred if total_pred > 0 else 0.0
    pos_agree = float(np.mean(pos_agreements)) if pos_agreements else 0.0

    return {
        "N_Ref": n_ref,
        "N_Pred": total_pred,
        "TP": tp,
        "FP_Insertions": fp,
        "FN_Deletions": fn,
        "Precision": round(precision, 4),
        "Recall": round(recall, 4),
        "IoU_F1": round(f1, 4),
        "IoU_F0.5": round(f05, 4),
        "Slot_Error_Rate": round(ser, 4),
        "Positional_Agreement": round(pos_agree, 4),
        "Ungrounded_Fabrication_Rate": round(ufr, 4),
    }


def evaluate_dataset_per_category(
    ref_tasks: list[dict],
    pred_tasks: list[dict],
    ref_source: str = "annotations",
    pred_source: str = "predictions",
    iou_threshold: float = 0.50,
    coalesce_gap: int = -1,
    coverage_threshold: float = 0.50,
) -> tuple[dict[str, dict], dict[str, list], dict[str, dict]]:
    def _filename_or_company_discriminator(task: dict) -> str:
        data = task.get("data", {}) if isinstance(task, dict) else {}
        if not isinstance(data, dict):
            return ""
        for field in ("filename", "file_name", "source_file"):
            val = data.get(field)
            if val and isinstance(val, str) and val.strip():
                stem = Path(val.strip()).stem
                if stem:
                    return stem
        return str(data.get("company_name", "")).strip()

    ref_base_counts = Counter(get_task_join_key(t, idx) for idx, t in enumerate(ref_tasks))
    pred_base_counts = Counter(get_task_join_key(t, idx) for idx, t in enumerate(pred_tasks))
    colliding_base_keys = {
        k for k, c in ref_base_counts.items() if c > 1
    } | {
        k for k, c in pred_base_counts.items() if c > 1
    }

    def _resolved_task_key(task: dict, idx: int) -> str:
        base_k = get_task_join_key(task, idx)
        if base_k in colliding_base_keys:
            disc = _filename_or_company_discriminator(task)
            if disc:
                return f"{base_k}::{disc}"
        return base_k

    ref_by_key: dict[str, dict] = {}
    ref_key_order: list[str] = []
    cname_counts: Counter = Counter()
    period_counts: Counter = Counter()
    ref_period_alias_to_key: dict[str, str] = {}
    ref_cname_alias_to_key: dict[str, str] = {}

    for idx, t in enumerate(ref_tasks):
        k = _resolved_task_key(t, idx)
        if k in ref_by_key:
            sys.stderr.write(f"Warning: Duplicate join key in ref_tasks: {k}\n")
        else:
            ref_key_order.append(k)
        ref_by_key[k] = t

        data = t.get("data", {}) if isinstance(t, dict) else {}
        cname = str(data.get("company_name", "")).strip()
        period = str(data.get("filing_period", "")).strip()
        if cname and period:
            p_alias = f"{cname}::{period}"
            period_counts[p_alias] += 1
            ref_period_alias_to_key[p_alias] = k
        if cname:
            cname_counts[cname] += 1
            ref_cname_alias_to_key[cname] = k

    # Build ref_alias_to_key only for aliases that map uniquely (count == 1)
    unique_period_aliases = {
        alias: k for alias, k in ref_period_alias_to_key.items()
        if period_counts[alias] == 1
    }
    unique_cname_aliases = {
        alias: k for alias, k in ref_cname_alias_to_key.items()
        if cname_counts[alias] == 1
    }

    pred_by_key: dict[str, dict] = {}
    pred_key_order: list[str] = []
    for idx, t in enumerate(pred_tasks):
        k = _resolved_task_key(t, idx)
        if k not in ref_by_key:
            pred_acc = get_task_accession(t)
            # NEVER apply alias fallback if pred_acc is non-empty
            if not pred_acc:
                data = t.get("data", {}) if isinstance(t, dict) else {}
                cname = str(data.get("company_name", "")).strip()
                period = str(data.get("filing_period", "")).strip()
                p_alias = f"{cname}::{period}" if (cname and period) else ""

                candidate_k = None
                # Only fall back to company_name::period (if unique in ref and unclaimed in pred_by_key)
                if p_alias and p_alias in unique_period_aliases:
                    cand = unique_period_aliases[p_alias]
                    if cand not in pred_by_key:
                        candidate_k = cand
                # or bare company_name (if period is empty, cname_counts[cname] == 1, and unclaimed in pred_by_key)
                elif not period and cname and cname in unique_cname_aliases:
                    cand = unique_cname_aliases[cname]
                    if cand not in pred_by_key:
                        candidate_k = cand

                if candidate_k is not None:
                    k = candidate_k

        if k in pred_by_key:
            sys.stderr.write(f"Warning: Duplicate join key in pred_tasks: {k}\n")
        else:
            pred_key_order.append(k)
        pred_by_key[k] = t

    ref_keys = set(ref_by_key.keys())
    pred_keys = set(pred_by_key.keys())
    ref_only_keys = [k for k in ref_key_order if k not in pred_keys]
    pred_only_keys = [k for k in pred_key_order if k not in ref_keys]
    if ref_only_keys:
        sys.stderr.write(
            f"Warning: {len(ref_only_keys)} keys appear only in ref_tasks (e.g. {ref_only_keys[:3]})\n"
        )
    if pred_only_keys:
        sys.stderr.write(
            f"Warning: {len(pred_only_keys)} keys appear only in pred_tasks (e.g. {pred_only_keys[:3]})\n"
        )

    all_keys = list(ref_key_order) + [k for k in pred_key_order if k not in ref_keys]

    cat_totals = {
        cat: {"tp": 0, "fp": 0, "fn": 0, "ungrounded": 0, "pos_agreements": []}
        for cat in CATEGORIES
    }
    cov_totals = {
        cat: {
            "n_ref_spans": 0,
            "ref_spans_covered": 0,
            "n_pred_spans": 0,
            "pred_spans_grounded": 0,
            "tp_bytes": 0,
            "ref_bytes": 0,
            "pred_bytes": 0,
        }
        for cat in CATEGORIES
    }
    diagnostics = {
        cat: {
            "tp_pairs": [],
            "tp_spans": [],
            "fp_spans": [],
            "fn_spans": [],
            "split_warnings": [],
            "unmatched_divergences": [],
            "ref_only_divergences": [],
        }
        for cat in CATEGORIES
    }

    for idx, key in enumerate(all_keys):
        ref_task = ref_by_key.get(key, {})
        pred_task = pred_by_key.get(key, {})

        r_data = ref_task.get("data", {}) if isinstance(ref_task, dict) else {}
        p_data = pred_task.get("data", {}) if isinstance(pred_task, dict) else {}

        cname = r_data.get("company_name") or p_data.get("company_name") or f"doc_{idx}"
        cik = r_data.get("cik") or p_data.get("cik") or ""
        period = r_data.get("filing_period") or p_data.get("filing_period") or ""
        accession = get_task_accession(ref_task) or get_task_accession(pred_task) or ""

        ref_all = extract_spans_from_task(ref_task, source=ref_source) if ref_task else []
        pred_all = extract_spans_from_task(pred_task, source=pred_source) if pred_task else []

        for cat in CATEGORIES:
            r_cat = [s for s in ref_all if cat in s["labels"]]
            p_cat = [s for s in pred_all if cat in s["labels"]]

            # Bidirectional coverage tracking via interval merging
            r_intervals = merge_intervals([(s["start"], s["end"]) for s in r_cat if not s.get("ungrounded")])
            p_intervals = merge_intervals([(s["start"], s["end"]) for s in p_cat if not s.get("ungrounded")])

            r_bytes_count = total_interval_bytes(r_intervals)
            p_bytes_count = total_interval_bytes(p_intervals)
            tp_intervals = intersect_interval_lists(r_intervals, p_intervals)
            tp_b = total_interval_bytes(tp_intervals)

            cov_totals[cat]["tp_bytes"] += tp_b
            cov_totals[cat]["ref_bytes"] += r_bytes_count
            cov_totals[cat]["pred_bytes"] += p_bytes_count

            cov_totals[cat]["n_ref_spans"] += len(r_cat)
            for s in r_cat:
                if not s.get("ungrounded") and s["end"] > s["start"]:
                    s_len = s["end"] - s["start"]
                    overlap = interval_coverage_bytes(s["start"], s["end"], p_intervals)
                    if (overlap / s_len) >= coverage_threshold:
                        cov_totals[cat]["ref_spans_covered"] += 1

            cov_totals[cat]["n_pred_spans"] += len(p_cat)
            for s in p_cat:
                if not s.get("ungrounded") and s["end"] > s["start"]:
                    s_len = s["end"] - s["start"]
                    overlap = interval_coverage_bytes(s["start"], s["end"], r_intervals)
                    if (overlap / s_len) >= coverage_threshold:
                        cov_totals[cat]["pred_spans_grounded"] += 1

            if coalesce_gap >= 0:
                r_cat = coalesce_adjacent_spans(r_cat, max_gap=coalesce_gap)
                p_cat = coalesce_adjacent_spans(p_cat, max_gap=coalesce_gap)

            res = match_category_spans_for_doc(r_cat, p_cat, iou_threshold=iou_threshold)
            cat_totals[cat]["tp"] += res["tp"]
            cat_totals[cat]["fp"] += res["fp"]
            cat_totals[cat]["fn"] += res["fn"]
            cat_totals[cat]["ungrounded"] += res["ungrounded"]
            cat_totals[cat]["pos_agreements"].extend(res["pos_agreements"])

            for r_span, p_span, iou_val, pos_val in res["tp_pairs"]:
                diagnostics[cat]["tp_pairs"].append({
                    "accession": accession,
                    "filing_key": key,
                    "company": cname, "cik": cik, "period": period,
                    "ref_text": r_span["text"], "pred_text": p_span["text"],
                    "start": p_span["start"], "end": p_span["end"],
                    "iou": round(iou_val, 4), "pos_agreement": round(pos_val, 4)
                })
                diagnostics[cat]["tp_spans"].append({
                    "accession": accession,
                    "filing_key": key,
                    "company": cname, "cik": cik, "period": period,
                    "category": cat,
                    "start": p_span["start"], "end": p_span["end"],
                    "text": p_span["text"],
                    "iou": round(iou_val, 4),
                })
            for p_span in res["fp_spans"]:
                max_ov = max([byte_iou(r_s, p_span) for r_s in r_cat], default=0.0)
                rec = {
                    "accession": accession,
                    "filing_key": key,
                    "company": cname, "cik": cik, "period": period,
                    "category": cat,
                    "start": p_span["start"], "end": p_span["end"],
                    "text": p_span["text"],
                    "ungrounded": p_span.get("ungrounded", False),
                    "max_ref_iou": round(max_ov, 4),
                }
                diagnostics[cat]["fp_spans"].append(rec)
                if max_ov == 0.0 and not p_span.get("ungrounded"):
                    diagnostics[cat]["unmatched_divergences"].append(rec)

            for r_span in res["fn_spans"]:
                max_p_ov = max([byte_iou(r_span, p_s) for p_s in p_cat], default=0.0)
                fn_rec = {
                    "accession": accession,
                    "filing_key": key,
                    "company": cname, "cik": cik, "period": period,
                    "category": cat,
                    "start": r_span["start"], "end": r_span["end"],
                    "text": r_span["text"],
                    "ungrounded": r_span.get("ungrounded", False),
                    "max_pred_iou": round(max_p_ov, 4),
                }
                diagnostics[cat]["fn_spans"].append(fn_rec)
                if max_p_ov == 0.0 and not r_span.get("ungrounded"):
                    diagnostics[cat]["ref_only_divergences"].append(fn_rec)

            for sw in res["split_warnings"]:
                diagnostics[cat]["split_warnings"].append({
                    "accession": accession,
                    "filing_key": key,
                    "company": cname, "category": cat,
                    "ref_text": sw["ref_span"]["text"],
                    "fragments": [f["text"] for f in sw["pred_fragments"]],
                })

    diagnostics["_reconcile_meta"] = {
        "all_keys": all_keys,
        "ref_keys": ref_key_order,
        "pred_keys": pred_key_order,
        "ref_only_keys": ref_only_keys,
        "pred_only_keys": pred_only_keys,
    }

    metrics_table = {}
    tot_tp = tot_fp = tot_fn = tot_ung = 0
    all_pos = []

    for cat in CATEGORIES:
        t = cat_totals[cat]
        metrics_table[cat] = compute_metrics_from_counts(
            t["tp"], t["fp"], t["fn"], t["ungrounded"], t["pos_agreements"]
        )
        tot_tp += t["tp"]
        tot_fp += t["fp"]
        tot_fn += t["fn"]
        tot_ung += t["ungrounded"]
        all_pos.extend(t["pos_agreements"])

    metrics_table["MICRO_AVERAGE"] = compute_metrics_from_counts(
        tot_tp, tot_fp, tot_fn, tot_ung, all_pos
    )

    active_cats = [c for c in CATEGORIES if metrics_table[c]["N_Ref"] > 0 or metrics_table[c]["N_Pred"] > 0]
    if active_cats:
        metrics_table["MACRO_AVERAGE"] = {
            "N_Ref": sum(metrics_table[c]["N_Ref"] for c in CATEGORIES),
            "N_Pred": sum(metrics_table[c]["N_Pred"] for c in CATEGORIES),
            "TP": tot_tp,
            "FP_Insertions": tot_fp,
            "FN_Deletions": tot_fn,
            "Precision": round(float(np.mean([metrics_table[c]["Precision"] for c in active_cats])), 4),
            "Recall": round(float(np.mean([metrics_table[c]["Recall"] for c in active_cats])), 4),
            "IoU_F1": round(float(np.mean([metrics_table[c]["IoU_F1"] for c in active_cats])), 4),
            "IoU_F0.5": round(float(np.mean([metrics_table[c]["IoU_F0.5"] for c in active_cats])), 4),
            "Slot_Error_Rate": round(float(np.mean([metrics_table[c]["Slot_Error_Rate"] for c in active_cats])), 4),
            "Positional_Agreement": round(float(np.mean([metrics_table[c]["Positional_Agreement"] for c in active_cats])), 4),
            "Ungrounded_Fabrication_Rate": round(float(np.mean([metrics_table[c]["Ungrounded_Fabrication_Rate"] for c in active_cats])), 4),
        }

    coverage_table = {}
    tot_ref_s = tot_pred_s = tot_ref_cov = tot_pred_gr = 0
    tot_ref_b = tot_pred_b = tot_tp_b = 0

    for cat in CATEGORIES:
        t = cov_totals[cat]
        n_ref_s = t["n_ref_spans"]
        n_pred_s = t["n_pred_spans"]
        ref_cov = t["ref_spans_covered"]
        pred_gr = t["pred_spans_grounded"]

        sp_prec = pred_gr / n_pred_s if n_pred_s > 0 else 0.0
        sp_rec = ref_cov / n_ref_s if n_ref_s > 0 else 0.0
        sp_f1 = (2 * sp_prec * sp_rec) / (sp_prec + sp_rec) if (sp_prec + sp_rec) > 0 else 0.0

        r_b = t["ref_bytes"]
        p_b = t["pred_bytes"]
        tp_b = t["tp_bytes"]
        b_prec = tp_b / p_b if p_b > 0 else 0.0
        b_rec = tp_b / r_b if r_b > 0 else 0.0
        b_f1 = (2 * b_prec * b_rec) / (b_prec + b_rec) if (b_prec + b_rec) > 0 else 0.0

        coverage_table[cat] = {
            "N_Ref_Spans": n_ref_s,
            "N_Pred_Spans": n_pred_s,
            "Covered_Ref_Spans": ref_cov,
            "Grounded_Pred_Spans": pred_gr,
            "Span_Precision": round(sp_prec, 4),
            "Span_Recall": round(sp_rec, 4),
            "Span_F1": round(sp_f1, 4),
            "Byte_Ref": r_b,
            "Byte_Pred": p_b,
            "Byte_TP": tp_b,
            "Byte_Precision": round(b_prec, 4),
            "Byte_Recall": round(b_rec, 4),
            "Byte_F1": round(b_f1, 4),
        }

        tot_ref_s += n_ref_s
        tot_pred_s += n_pred_s
        tot_ref_cov += ref_cov
        tot_pred_gr += pred_gr
        tot_ref_b += r_b
        tot_pred_b += p_b
        tot_tp_b += tp_b

    micro_sp_prec = tot_pred_gr / tot_pred_s if tot_pred_s > 0 else 0.0
    micro_sp_rec = tot_ref_cov / tot_ref_s if tot_ref_s > 0 else 0.0
    micro_sp_f1 = (2 * micro_sp_prec * micro_sp_rec) / (micro_sp_prec + micro_sp_rec) if (micro_sp_prec + micro_sp_rec) > 0 else 0.0

    micro_b_prec = tot_tp_b / tot_pred_b if tot_pred_b > 0 else 0.0
    micro_b_rec = tot_tp_b / tot_ref_b if tot_ref_b > 0 else 0.0
    micro_b_f1 = (2 * micro_b_prec * micro_b_rec) / (micro_b_prec + micro_b_rec) if (micro_b_prec + micro_b_rec) > 0 else 0.0

    coverage_table["MICRO_AVERAGE"] = {
        "N_Ref_Spans": tot_ref_s,
        "N_Pred_Spans": tot_pred_s,
        "Covered_Ref_Spans": tot_ref_cov,
        "Grounded_Pred_Spans": tot_pred_gr,
        "Span_Precision": round(micro_sp_prec, 4),
        "Span_Recall": round(micro_sp_rec, 4),
        "Span_F1": round(micro_sp_f1, 4),
        "Byte_Ref": tot_ref_b,
        "Byte_Pred": tot_pred_b,
        "Byte_TP": tot_tp_b,
        "Byte_Precision": round(micro_b_prec, 4),
        "Byte_Recall": round(micro_b_rec, 4),
        "Byte_F1": round(micro_b_f1, 4),
    }

    cov_active = [c for c in CATEGORIES if coverage_table[c]["N_Ref_Spans"] > 0 or coverage_table[c]["N_Pred_Spans"] > 0]
    if cov_active:
        coverage_table["MACRO_AVERAGE"] = {
            "N_Ref_Spans": tot_ref_s,
            "N_Pred_Spans": tot_pred_s,
            "Covered_Ref_Spans": tot_ref_cov,
            "Grounded_Pred_Spans": tot_pred_gr,
            "Span_Precision": round(float(np.mean([coverage_table[c]["Span_Precision"] for c in cov_active])), 4),
            "Span_Recall": round(float(np.mean([coverage_table[c]["Span_Recall"] for c in cov_active])), 4),
            "Span_F1": round(float(np.mean([coverage_table[c]["Span_F1"] for c in cov_active])), 4),
            "Byte_Ref": tot_ref_b,
            "Byte_Pred": tot_pred_b,
            "Byte_TP": tot_tp_b,
            "Byte_Precision": round(float(np.mean([coverage_table[c]["Byte_Precision"] for c in cov_active])), 4),
            "Byte_Recall": round(float(np.mean([coverage_table[c]["Byte_Recall"] for c in cov_active])), 4),
            "Byte_F1": round(float(np.mean([coverage_table[c]["Byte_F1"] for c in cov_active])), 4),
        }

    return metrics_table, diagnostics, coverage_table


def generate_regex_guidance(diagnostics: dict[str, list]) -> dict[str, Any]:
    guidance = {}
    for cat in CATEGORIES:
        tp_texts = [item["ref_text"] for item in diagnostics[cat]["tp_pairs"]]
        fp_texts = [item["text"] for item in diagnostics[cat]["fp_spans"]]

        ngram_counts = Counter()
        fp_ngram_counts = Counter()

        for txt in tp_texts:
            words = [w.lower() for w in re.findall(r"[a-zA-Z0-9%\-]+", txt) if w.lower() not in STOPWORDS and len(w) > 2]
            for n in (2, 3):
                for i in range(len(words) - n + 1):
                    ngram_counts[" ".join(words[i:i+n])] += 1

        for txt in fp_texts:
            words = [w.lower() for w in re.findall(r"[a-zA-Z0-9%\-]+", txt) if w.lower() not in STOPWORDS and len(w) > 2]
            for n in (2, 3):
                for i in range(len(words) - n + 1):
                    fp_ngram_counts[" ".join(words[i:i+n])] += 1

        distinctive_anchors = []
        for phrase, count in ngram_counts.most_common(25):
            fp_c = fp_ngram_counts.get(phrase, 0)
            distinctive_anchors.append({
                "phrase": phrase,
                "tp_Hits": count,
                "fp_Hits": fp_c,
                "precision_ratio": round(count / max(1, count + fp_c), 3),
            })

        pct_to_year_distances = []
        for txt in tp_texts:
            for m_pct in re.finditer(r"\b\d{1,3}(?:\.\d+)?\s*%", txt):
                for m_yr in re.finditer(r"\b20[2-5]\d\b", txt):
                    dist = abs(m_yr.start() - m_pct.end())
                    if dist <= 250:
                        pct_to_year_distances.append(dist)

        rec_window = int(np.percentile(pct_to_year_distances, 90)) if pct_to_year_distances else 80

        guidance[cat] = {
            "validated_tp_count": len(tp_texts),
            "recommended_char_proximity_window": rec_window,
            "top_lexical_anchors": distinctive_anchors[:10],
            "negative_lookahead_candidates_from_fps": [
                {"phrase": p, "fp_count": c} for p, c in fp_ngram_counts.most_common(10)
                if ngram_counts.get(p, 0) == 0
            ],
        }
    return guidance


def sample_100_unmatched_divergences(
    diagnostics: dict[str, list],
    sample_size: int = 100,
    seed: int = 42,
) -> list[dict]:
    rng = random.Random(seed)
    pools = {cat: [dict(item) for item in diagnostics[cat]["unmatched_divergences"]] for cat in CATEGORIES}
    total_available = sum(len(v) for v in pools.values())

    if total_available == 0 or sample_size <= 0:
        return []

    if total_available <= sample_size:
        combined = [dict(item) for cat in CATEGORIES for item in pools[cat]]
        for idx, item in enumerate(combined, 1):
            item["spot_check_id"] = f"SC_{idx:03d}"
            item["human_verdict_tp_or_fp"] = ""
            item["auditor_notes"] = ""
        return combined

    sampled = []
    quotas = {}
    remaining = sample_size
    for cat in CATEGORIES:
        prop = len(pools[cat]) / total_available
        q = min(len(pools[cat]), int(round(prop * sample_size)))
        quotas[cat] = q
        remaining -= q

    if remaining > 0:
        sorted_cats = sorted(CATEGORIES, key=lambda c: len(pools[c]) - quotas[c], reverse=True)
        for cat in sorted_cats:
            if remaining <= 0:
                break
            if quotas[cat] < len(pools[cat]):
                quotas[cat] += 1
                remaining -= 1

    while remaining < 0:
        eligible = [c for c in CATEGORIES if quotas[c] > 0]
        if not eligible:
            break
        eligible.sort(key=lambda c: quotas[c], reverse=True)
        for cat in eligible:
            if remaining >= 0:
                break
            quotas[cat] -= 1
            remaining += 1

    for cat in CATEGORIES:
        if quotas[cat] > 0:
            chosen = rng.sample(pools[cat], quotas[cat])
            sampled.extend([dict(item) for item in chosen])

    for idx, item in enumerate(sampled[:sample_size], 1):
        item["spot_check_id"] = f"SC_{idx:03d}"
        item["human_verdict_tp_or_fp"] = ""
        item["auditor_notes"] = ""

    return sampled[:sample_size]


def print_coverage_table(title: str, cov_table: dict[str, dict]) -> None:
    print(f"\n{'=' * 116}")
    print(f" {title}")
    print(f"{'=' * 116}")
    header = f"{'Category':<18} | {'Span Prec':>9} | {'Span Rec':>9} | {'Span F1':>8} | {'Byte Prec':>9} | {'Byte Rec':>9} | {'Byte F1':>8} | {'Ref Spans':>9} | {'Pred Spans':>10}"
    print(header)
    print("-" * 116)
    for cat in CATEGORIES + ["MICRO_AVERAGE", "MACRO_AVERAGE"]:
        if cat not in cov_table:
            continue
        if cat == "MICRO_AVERAGE":
            print("-" * 116)
        m = cov_table[cat]
        print(
            f"{cat:<18} | {m['Span_Precision']:>8.2%} | {m['Span_Recall']:>8.2%} | {m['Span_F1']:>8.4f} | "
            f"{m['Byte_Precision']:>8.2%} | {m['Byte_Recall']:>8.2%} | {m['Byte_F1']:>8.4f} | "
            f"{m['N_Ref_Spans']:>9} | {m['N_Pred_Spans']:>10}"
        )
    print(f"{'=' * 116}\n")


def print_metrics_table(title: str, metrics_table: dict[str, dict]) -> None:
    print(f"\n{'=' * 112}")
    print(f" {title}")
    print(f"{'=' * 112}")
    header = f"{'Category':<18} | {'N_Ref':>5} | {'N_Pred':>6} | {'IoU F1':>7} | {'IoU F0.5':>8} | {'SER':>7} | {'PosAgree':>8} | {'UFR':>6}"
    print(header)
    print("-" * 112)
    for cat in CATEGORIES + ["MICRO_AVERAGE", "MACRO_AVERAGE"]:
        if cat not in metrics_table:
            continue
        if cat == "MICRO_AVERAGE":
            print("-" * 112)
        m = metrics_table[cat]
        print(
            f"{cat:<18} | {m['N_Ref']:>5} | {m['N_Pred']:>6} | "
            f"{m['IoU_F1']:>7.4f} | {m['IoU_F0.5']:>8.4f} | "
            f"{m['Slot_Error_Rate']:>7.4f} | {m['Positional_Agreement']:>8.4f} | "
            f"{m['Ungrounded_Fabrication_Rate']:>6.4f}"
        )
    print(f"{'=' * 112}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate per-category metrics (F1, F0.5, SER, Positional Agreement) across .json or .asv files."
    )
    parser.add_argument(
        "--mode",
        choices=["round_eval", "regex_guidance", "corpus_reconcile"],
        default="round_eval",
    )
    parser.add_argument("--ref_file", "--ref_json", dest="ref_file", required=True, help="Path to Reference .json or .asv file.")
    parser.add_argument("--pred_file", "--pred_json", dest="pred_file", required=True, help="Path to Prediction .json or .asv file.")
    parser.add_argument("--ref_source", default="auto", choices=["annotations", "predictions", "auto"])
    parser.add_argument("--pred_source", default="predictions", choices=["annotations", "predictions", "auto"])
    parser.add_argument("--iou_threshold", type=float, default=0.50)
    parser.add_argument("--coverage_threshold", type=float, default=0.50, help="Overlap threshold for bidirectional span coverage (default: 0.50).")
    parser.add_argument("--coalesce_gap", type=int, default=-1, help="If >= 0, coalesce same-category spans within N bytes.")
    parser.add_argument("--out_prefix", default="eval_output", help="Prefix for output reports.")
    args = parser.parse_args()

    if args.mode == "corpus_reconcile" and args.ref_source == "annotations":
        args.ref_source = "auto"

    ref_tasks = load_tasks_from_json_or_asv(args.ref_file)
    pred_tasks = load_tasks_from_json_or_asv(args.pred_file)

    metrics_table, diagnostics, coverage_table = evaluate_dataset_per_category(
        ref_tasks,
        pred_tasks,
        ref_source=args.ref_source,
        pred_source=args.pred_source,
        iou_threshold=args.iou_threshold,
        coalesce_gap=args.coalesce_gap,
        coverage_threshold=args.coverage_threshold,
    )

    print_metrics_table(f"PER-CATEGORY MULTI-METRIC EVALUATION ({args.mode.upper()} - STRICT HUNGARIAN 1-TO-1 MATCHING)", metrics_table)
    print_coverage_table(f"PER-CATEGORY BIDIRECTIONAL COVERAGE EVALUATION ({args.mode.upper()} - COVERAGE TAU={args.coverage_threshold})", coverage_table)

    metrics_csv_path = f"{args.out_prefix}_per_category_metrics.csv"
    with open(metrics_csv_path, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "Category", "N_Ref", "N_Pred", "TP", "FP_Insertions", "FN_Deletions",
            "Precision", "Recall", "IoU_F1", "IoU_F0.5",
            "Slot_Error_Rate", "Positional_Agreement", "Ungrounded_Fabrication_Rate"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for cat, m in metrics_table.items():
            row = {"Category": cat}
            row.update(m)
            writer.writerow(row)
    print(f"[+] Saved per-category metrics table to: {metrics_csv_path}")

    cov_csv_path = f"{args.out_prefix}_bidirectional_coverage_metrics.csv"
    with open(cov_csv_path, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "Category", "N_Ref_Spans", "N_Pred_Spans", "Covered_Ref_Spans", "Grounded_Pred_Spans",
            "Span_Precision", "Span_Recall", "Span_F1",
            "Byte_Ref", "Byte_Pred", "Byte_TP", "Byte_Precision", "Byte_Recall", "Byte_F1"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for cat, m in coverage_table.items():
            row = {"Category": cat}
            row.update(m)
            writer.writerow(row)
    print(f"[+] Saved bidirectional coverage metrics table to: {cov_csv_path}")

    if args.mode == "round_eval":
        diag_path = f"{args.out_prefix}_prompt_upgrade_diagnostics.json"
        with open(diag_path, "w", encoding="utf-8") as f:
            json.dump(diagnostics, f, indent=2)
        print(f"[+] Saved prompt-upgrade error diagnostics to: {diag_path}")

    elif args.mode == "regex_guidance":
        guidance = generate_regex_guidance(diagnostics)
        guidance_path = f"{args.out_prefix}_regex_construction_guidance.json"
        with open(guidance_path, "w", encoding="utf-8") as f:
            json.dump(guidance, f, indent=2)
        print(f"[+] Saved post-Round 3 Regular Expression construction guidance to: {guidance_path}")

    elif args.mode == "corpus_reconcile":
        meta = diagnostics.get("_reconcile_meta", {})
        all_keys = meta.get("all_keys", [])
        ref_keys = set(meta.get("ref_keys", []))
        pred_keys = set(meta.get("pred_keys", []))
        ref_only_keys = meta.get("ref_only_keys", [])
        pred_only_keys = meta.get("pred_only_keys", [])

        reconcile_json_path = f"{args.out_prefix}_reconcile_divergences.json"
        reconcile_payload = {
            "summary": {
                "total_filings_evaluated": len(all_keys),
                "matched_filings": len(ref_keys & pred_keys),
                "ref_only_filings": len(ref_only_keys),
                "pred_only_filings": len(pred_only_keys),
                "total_ref_spans": sum(coverage_table[cat]["N_Ref_Spans"] for cat in CATEGORIES),
                "total_pred_spans": sum(coverage_table[cat]["N_Pred_Spans"] for cat in CATEGORIES),
                "total_concordant_tp_spans": sum(len(diagnostics[cat]["tp_spans"]) for cat in CATEGORIES),
                "total_ref_only_divergences": sum(len(diagnostics[cat]["ref_only_divergences"]) for cat in CATEGORIES),
                "total_pred_only_divergences": sum(len(diagnostics[cat]["unmatched_divergences"]) for cat in CATEGORIES),
            },
            "categories": {
                cat: {
                    "ref_only_divergences": diagnostics[cat]["ref_only_divergences"],
                    "pred_only_divergences": diagnostics[cat]["unmatched_divergences"],
                    "concordant_tp_spans": diagnostics[cat]["tp_spans"],
                    "counts": {
                        "ref_only_divergences": len(diagnostics[cat]["ref_only_divergences"]),
                        "pred_only_divergences": len(diagnostics[cat]["unmatched_divergences"]),
                        "concordant_tp_spans": len(diagnostics[cat]["tp_spans"]),
                    },
                }
                for cat in CATEGORIES
            },
        }
        with open(reconcile_json_path, "w", encoding="utf-8") as f:
            json.dump(reconcile_payload, f, indent=2)
        print(f"[+] Saved corpus reconciliation divergences to: {reconcile_json_path}")

        spot_check_100 = sample_100_unmatched_divergences(diagnostics, sample_size=100, seed=42)
        sc_json = f"{args.out_prefix}_spot_check_100_divergences.json"
        sc_csv = f"{args.out_prefix}_spot_check_100_divergences.csv"
        with open(sc_json, "w", encoding="utf-8") as f:
            json.dump(spot_check_100, f, indent=2)
        if spot_check_100:
            with open(sc_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(spot_check_100[0].keys()))
                writer.writeheader()
                writer.writerows(spot_check_100)
            if asv_codec is not None:
                sc_asv = f"{args.out_prefix}_spot_check_100_divergences.asv"
                sc_schema = [
                    (
                        k,
                        "int"
                        if k in ("start", "end")
                        else (
                            "float"
                            if k in ("max_ref_iou", "max_pred_iou")
                            else (
                                "bool"
                                if k == "ungrounded"
                                else ("pk" if k == "spot_check_id" else "str")
                            )
                        ),
                    )
                    for k in spot_check_100[0].keys()
                ]
                asv_bytes = asv_codec.dumps_asv_objects(
                    {"spot_check": {"schema": sc_schema, "rows": spot_check_100}},
                    pretty=True,
                )
                Path(sc_asv).write_bytes(asv_bytes)
                print(f"[+] Saved 100 stratified unmatched divergences ASV to: {sc_asv}")
        print(f"[+] Saved 100 stratified unmatched LLM divergences for spot-checking to: {sc_csv} and {sc_json}")


if __name__ == "__main__":
    main()