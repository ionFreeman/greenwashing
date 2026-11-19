import os
import sys
from collections import defaultdict
from pathlib import Path

# Resolve environment mismatch if running via Windows py launcher (3.15) with machine PYTHONHOME (3.14)
if "3.15" in sys.version and "pythoncore-3.14" in os.environ.get("PYTHONHOME", ""):
    sys.path = [p.replace("pythoncore-3.14-64", "pythoncore-3.15-64") for p in sys.path]

import json

# Locate data paths dynamically relative to this script's directory
SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent

DIAG_FILE = BASE_DIR / "qwen_round2_coalesced_prompt_upgrade_diagnostics.json"
REF_FILE = BASE_DIR / "seed_set" / "greenwashing-humanannotated-20261108.json"


def generate_true_discrepancy_table():
    # Load universe of companies from reference file if available
    companies = set()
    if REF_FILE.exists():
        try:
            with open(REF_FILE, "r", encoding="utf-8") as f:
                ref_data = json.load(f)
                for task in ref_data:
                    cname = task.get("data", {}).get("company_name") or task.get("data", {}).get("company")
                    if cname:
                        companies.add(cname)
        except Exception as e:
            print(f"[!] Warning reading reference file: {e}")

    # Track metrics per company from diagnostics
    company_stats = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})

    if not DIAG_FILE.exists():
        print(f"[!] Diagnostics file not found: {DIAG_FILE}")
        return

    try:
        with open(DIAG_FILE, "r", encoding="utf-8") as f:
            diag_data = json.load(f)

        for cat, data in diag_data.items():
            for item in data.get("tp_spans", []):
                cname = item.get("company", "Unknown")
                company_stats[cname]["tp"] += 1
                companies.add(cname)
            for item in data.get("fp_spans", []):
                cname = item.get("company", "Unknown")
                company_stats[cname]["fp"] += 1
                companies.add(cname)
            for item in data.get("fn_spans", []):
                cname = item.get("company", "Unknown")
                company_stats[cname]["fn"] += 1
                companies.add(cname)

    except Exception as e:
        print(f"[!] Error loading diagnostics file: {e}")
        return

    # Print the Markdown table headers
    print("| Corporation | Human Annotation Count | Qwen Annotation Count | Overlap (True Positives) |")
    print("| :--- | :---: | :---: | :---: |")

    total_human = 0
    total_qwen = 0
    total_tp = 0

    # Sort alphabetically and print per-company counts
    for company in sorted(companies):
        stats = company_stats[company]
        tp = stats["tp"]
        fp = stats["fp"]
        fn = stats["fn"]

        human_count = tp + fn
        qwen_count = tp + fp

        total_human += human_count
        total_qwen += qwen_count
        total_tp += tp

        print(f"| {company} | {human_count} | {qwen_count} | {tp} |")

    # Print totals row
    print(f"| **TOTAL ({len(companies)} Companies)** | **{total_human}** | **{total_qwen}** | **{total_tp}** |")


if __name__ == "__main__":
    generate_true_discrepancy_table()
