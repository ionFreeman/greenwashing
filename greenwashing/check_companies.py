import os
from pathlib import Path
import re

downloaded_dir = Path("greenwashing/downloaded_10ks")
files = list(downloaded_dir.glob("*.txt"))

companies = {}
for f in files:
    # Pattern: Name_CIK_Accession.txt
    parts = f.stem.split("_")
    if len(parts) >= 3:
        name = parts[0]
        cik = parts[1]
        accession = "_".join(parts[2:])
        companies.setdefault((name, cik), []).append((f, accession))

print(f"Total files: {len(files)}")
print(f"Total unique (name, CIK) companies: {len(companies)}")

# Sort by name
sorted_comps = sorted(companies.keys(), key=lambda x: x[0].lower())
with open("greenwashing/companies_in_downloaded_10ks.txt", "w", encoding="utf-8") as out:
    for name, cik in sorted_comps:
        out.write(f"{name}\t{cik}\t{len(companies[(name, cik)])}\n")

print("Wrote greenwashing/companies_in_downloaded_10ks.txt")
