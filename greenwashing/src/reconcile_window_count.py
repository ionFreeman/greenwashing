import json
from collections import Counter
from pathlib import Path

SEARCH_ROOTS = [
    Path.cwd(),
    Path(r"C:\Users\ion\git\GreenwashingTriples\greenwashing"),
    Path(r"G:\My Drive\pace_dissertation"),
]

EXCLUDE_TOKENS = ("diagnostics", "audit", "neon", "summary", "guidance", "metrics")

def find_first(patterns, exclude_tokens=()):
    for root in SEARCH_ROOTS:
        if not root.exists():
            continue
        for pat in patterns:
            for m in sorted(root.rglob(pat)):
                low = m.name.lower()
                if any(tok in low for tok in exclude_tokens):
                    continue
                return m
    return None

def task_name(t):
    d = t.get("data", {}) if isinstance(t.get("data"), dict) else {}
    return d.get("company_name") or d.get("company") or d.get("ticker") or f"Task {t.get('id')}"

def inspect_ls_json(path):
    with open(path, "r", encoding="utf-8") as f:
        tasks = json.load(f)
    if not isinstance(tasks, list):
        raise ValueError(f"Expected list of Label Studio tasks in {path.name}, got {type(tasks).__name__}")

    all_names = set()
    active_ann, active_pred = set(), set()
    ann_cat_docs, pred_cat_docs = Counter(), Counter()
    ann_span_total = 0

    for t in tasks:
        if not isinstance(t, dict):
            continue
        name = task_name(t)
        all_names.add(name)

        anns = [
            a for a in t.get("annotations", [])
            if isinstance(a, dict) and not a.get("was_cancelled")
        ]
        ann_res = max(anns, key=lambda a: a.get("id", 0)).get("result", []) if anns else []
        ann_labels = set()
        for r in ann_res:
            if isinstance(r, dict) and r.get("type") == "labels" and r.get("from_name") == "claim_type":
                lbls = r.get("value", {}).get("labels", [])
                ann_span_total += len(lbls)
                ann_labels.update(lbls)
        if ann_labels:
            active_ann.add(name)
            for lbl in ann_labels:
                ann_cat_docs[lbl] += 1

        preds = [p for p in t.get("predictions", []) if isinstance(p, dict)]
        pred_labels = set()
        for p in preds:
            for r in p.get("result", []):
                if isinstance(r, dict) and r.get("type") == "labels":
                    pred_labels.update(r.get("value", {}).get("labels", []))
        if pred_labels:
            active_pred.add(name)
            for lbl in pred_labels:
                pred_cat_docs[lbl] += 1

    return len(all_names), all_names, active_ann, active_pred, ann_cat_docs, pred_cat_docs, ann_span_total

s1_path = find_first(["greenwashing-humanannotated-20261108.json"])
integ_path = find_first(["greenwashing-humanannotated-master-integrated.json"])
qwen_path = find_first(
    [
        "*round2*iter_3*.json",
        "*round_2*iter_3*.json",
        "*qwen*round2*.json",
        "*qwen*epp2*.json",
    ],
    exclude_tokens=EXCLUDE_TOKENS,
)

print("Stage 1:   ", s1_path)
print("Integrated:", integ_path)
print("Qwen run:  ", qwen_path)

n1, all1, s1_ann, _, s1_cats, _, s1_spans = inspect_ls_json(s1_path)
ni, alli, in_ann, in_pred, in_cats, in_pred_cats, in_spans = inspect_ls_json(integ_path)

in_active = in_ann if len(in_ann) >= len(in_pred) else in_pred
in_used_cats = in_cats if len(in_ann) >= len(in_pred) else in_pred_cats

print(f"\nStage 1:    {len(s1_ann)}/{n1} active docs ({s1_spans} raw category-span labels)")
print(f"Integrated: {len(in_ann)}/{ni} active via annotations ({in_spans} raw labels) | {len(in_pred)}/{ni} active via predictions")
print("Added in Integrated (integ - s1):", sorted(in_active - s1_ann))
print("Still 0 in Integrated:           ", sorted(alli - in_active))

print("\nPer-category document prevalence (out of 100):")
for c in ["Regulatory Risk", "Physical Risk", "Decarbonization", "Transition Risk", "Governance", "Green Financing"]:
    print(f"  {c:16s}: Stage 1 = {s1_cats[c]:2d} | Integrated = {in_used_cats[c]:2d}")

if qwen_path:
    nq, allq, q_ann, q_pred, _, _, _ = inspect_ls_json(qwen_path)
    q_active = q_pred if len(q_pred) >= len(q_ann) else q_ann
    print(f"\nQwen ({qwen_path.name}): {len(q_active)}/{nq} active docs")
    print("In Stage 1 but 0 in Qwen (s1 - qwen):", sorted(s1_ann - q_active))
    print("In Qwen but 0 in Stage 1 (qwen - s1):", sorted(q_active - s1_ann))
    print("In Integrated but 0 in Qwen:         ", sorted(in_active - q_active))