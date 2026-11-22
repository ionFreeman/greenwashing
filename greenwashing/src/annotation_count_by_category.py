import json
from collections import Counter

path = r"seed_set/greenwashing-humanannotated-master-integrated.json"  # adjust path if needed
with open(path, "r", encoding="utf-8") as f:
    tasks = json.load(f)

cats = [
    "Regulatory Risk", "Physical Risk", "Decarbonization",
    "Transition Risk", "Governance", "Green Financing"
]
doc_cats = Counter()
with_any = 0
zero_docs = []

for t in tasks:
    anns = [a for a in t.get("annotations", []) if not a.get("was_cancelled")]
    # Take the latest non-cancelled annotation per task (handles multi-annotation tasks like Task 17)
    results = max(anns, key=lambda a: a.get("id", 0)).get("result", []) if anns else []
    labels = {
        lbl
        for r in results
        if r.get("type") == "labels" and r.get("from_name") == "claim_type"
        for lbl in r.get("value", {}).get("labels", [])
    }
    if labels:
        with_any += 1
        for lbl in labels:
            doc_cats[lbl] += 1
    else:
        zero_docs.append(t.get("data", {}).get("company_name", f"Task {t.get('id')}"))

print(f"Total filings: {len(tasks)}")
print(f"Filings with >=1 climate annotation: {with_any}")
print(f"Filings with 0 climate annotations:  {len(zero_docs)}")
for c in cats:
    print(f"  {c}: {doc_cats[c]}")
print("Zero-annotation filings:", ", ".join(zero_docs))