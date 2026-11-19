#!/usr/bin/env python3
"""
evaluate_pipeline_rounds.py

Multi-Stage Evaluation, Prompt-Upgrade Diagnostic, Regex Guidance, and 2,500-Document
Reconciliation Suite for the GreenwashingTriples Dissertation Pipeline.
"""

import argparse
import csv
import json
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import linear_sum_assignment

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


def load_tasks_from_json_or_asv(file_path: str) -> list[dict]:
    p = Path(file_path)
    if p.suffix.lower() == ".asv":
        if asv_codec is None:
            raise RuntimeError("asv_codec.py must be in the Python path to load .asv files.")
        asv_bytes = p.read_bytes()
        objs = asv_codec.loads_asv_objects(asv_bytes)
        return asv_codec.asv_objects_to_label_studio(objs, populate_both=True)
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def extract_spans_from_task(task: dict, source: str = "auto") -> list[dict]:
    results = []
    if source == "annotations":
        if task.get("annotations") and task["annotations"][0].get("result"):
            results = task["annotations"][0]["result"]
    elif source == "predictions":
        if task.get("predictions") and task["predictions"][0].get("result"):
            results = task["predictions"][0]["result"]
    else:
        if task.get("annotations") and task["annotations"][0].get("result"):
            results = task["annotations"][0]["result"]
        elif task.get("predictions") and task["predictions"][0].get("result"):
            results = task["predictions"][0]["result"]

    spans = []
    for item in results:
        if item.get("type") == "labels" and item.get("from_name") == "claim_type":
            val = item.get("value", {})
            start = int(val.get("start", 0))
            end = int(val.get("end", 0))
            text = str(val.get("text", "")).strip()
            labels = val.get("labels", [])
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
) -> tuple[dict[str, dict], dict[str, list]]:
    pred_by_company = {
        t.get("data", {}).get("company_name", f"doc_{idx}"): t
        for idx, t in enumerate(pred_tasks)
    }

    cat_totals = {
        cat: {"tp": 0, "fp": 0, "fn": 0, "ungrounded": 0, "pos_agreements": []}
        for cat in CATEGORIES
    }
    diagnostics = {
        cat: {"tp_pairs": [], "tp_spans": [], "fp_spans": [], "fn_spans": [], "split_warnings": [], "unmatched_divergences": []}
        for cat in CATEGORIES
    }

    for idx, ref_task in enumerate(ref_tasks):
        cname = ref_task.get("data", {}).get("company_name", f"doc_{idx}")
        cik = ref_task.get("data", {}).get("cik", "")
        period = ref_task.get("data", {}).get("filing_period", "")
        pred_task = pred_by_company.get(cname, {})

        ref_all = extract_spans_from_task(ref_task, source=ref_source)
        pred_all = extract_spans_from_task(pred_task, source=pred_source) if pred_task else []

        for cat in CATEGORIES:
            r_cat = [s for s in ref_all if cat in s["labels"]]
            p_cat = [s for s in pred_all if cat in s["labels"]]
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
                    "company": cname, "cik": cik, "period": period,
                    "ref_text": r_span["text"], "pred_text": p_span["text"],
                    "start": p_span["start"], "end": p_span["end"],
                    "iou": round(iou_val, 4), "pos_agreement": round(pos_val, 4)
                })
                diagnostics[cat]["tp_spans"].append({
                    "company": cname, "cik": cik, "period": period,
                    "category": cat,
                    "start": p_span["start"], "end": p_span["end"],
                    "text": p_span["text"],
                    "iou": round(iou_val, 4),
                })
            for p_span in res["fp_spans"]:
                max_ov = max([byte_iou(r_s, p_span) for r_s in r_cat], default=0.0)
                rec = {
                    "company": cname, "cik": cik, "period": period,
                    "category": cat,
                    "start": p_span["start"], "end": p_span["end"],
                    "text": p_span["text"],
                    "ungrounded": p_span["ungrounded"],
                    "max_ref_iou": round(max_ov, 4),
                }
                diagnostics[cat]["fp_spans"].append(rec)
                if max_ov == 0.0 and not p_span["ungrounded"]:
                    diagnostics[cat]["unmatched_divergences"].append(rec)

            for r_span in res["fn_spans"]:
                diagnostics[cat]["fn_spans"].append({
                    "company": cname, "cik": cik, "period": period,
                    "category": cat,
                    "start": r_span["start"], "end": r_span["end"],
                    "text": r_span["text"],
                })
            for sw in res["split_warnings"]:
                diagnostics[cat]["split_warnings"].append({
                    "company": cname, "category": cat,
                    "ref_text": sw["ref_span"]["text"],
                    "fragments": [f["text"] for f in sw["pred_fragments"]],
                })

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

    return metrics_table, diagnostics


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
    pools = {cat: list(diagnostics[cat]["unmatched_divergences"]) for cat in CATEGORIES}
    total_available = sum(len(v) for v in pools.values())

    if total_available == 0:
        return []

    if total_available <= sample_size:
        combined = [item for cat in CATEGORIES for item in pools[cat]]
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

    sorted_cats = sorted(CATEGORIES, key=lambda c: len(pools[c]) - quotas[c], reverse=True)
    for cat in sorted_cats:
        if remaining <= 0:
            break
        if quotas[cat] < len(pools[cat]):
            quotas[cat] += 1
            remaining -= 1

    for cat in CATEGORIES:
        chosen = rng.sample(pools[cat], quotas[cat])
        sampled.extend(chosen)

    for idx, item in enumerate(sampled[:sample_size], 1):
        item["spot_check_id"] = f"SC_{idx:03d}"
        item["human_verdict_tp_or_fp"] = ""
        item["auditor_notes"] = ""

    return sampled[:sample_size]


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
    parser.add_argument("--ref_source", default="annotations", choices=["annotations", "predictions", "auto"])
    parser.add_argument("--pred_source", default="predictions", choices=["annotations", "predictions", "auto"])
    parser.add_argument("--iou_threshold", type=float, default=0.50)
    parser.add_argument("--coalesce_gap", type=int, default=-1, help="If >= 0, coalesce same-category spans within N bytes.")
    parser.add_argument("--out_prefix", default="eval_output", help="Prefix for output reports.")
    args = parser.parse_args()

    ref_tasks = load_tasks_from_json_or_asv(args.ref_file)
    pred_tasks = load_tasks_from_json_or_asv(args.pred_file)

    metrics_table, diagnostics = evaluate_dataset_per_category(
        ref_tasks,
        pred_tasks,
        ref_source=args.ref_source,
        pred_source=args.pred_source,
        iou_threshold=args.iou_threshold,
        coalesce_gap=args.coalesce_gap,
    )

    print_metrics_table(f"PER-CATEGORY MULTI-METRIC EVALUATION ({args.mode.upper()})", metrics_table)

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
                sc_schema = [(k, "int" if k in ("start", "end") else ("float" if k == "max_ref_iou" else ("pk" if k == "spot_check_id" else "str"))) for k in spot_check_100[0].keys()]
                asv_bytes = asv_codec.dumps_asv_objects({"spot_check": {"schema": sc_schema, "rows": spot_check_100}}, pretty=True)
                Path(sc_asv).write_bytes(asv_bytes)
        print(f"[+] Saved 100 stratified unmatched LLM divergences for spot-checking to: {sc_csv} and {sc_json}")


if __name__ == "__main__":
    main()