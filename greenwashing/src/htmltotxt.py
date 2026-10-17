import os
import pathlib
import re
from pathlib import Path
from bs4 import BeautifulSoup

# Original version from Gemini https://share.gemini.google/S81yZKjlJBy0
def extract_ixbrl_metadata(soup: BeautifulSoup) -> dict:
    """Extracts official SEC DEI metadata before the XBRL header is stripped."""
    fields = {
        "cik": "dei:EntityCentralIndexKey",
        "name": "dei:EntityRegistrantName",
        "form": "dei:DocumentType",
        "period_end": "dei:DocumentPeriodEndDate",
    }
    meta = {}
    for key, tag_name in fields.items():
        node = soup.find(attrs={"name": re.compile(f"^{tag_name}$", re.I)})
        meta[key] = node.get_text(strip=True) if node else "UNKNOWN"

    if meta["cik"] != "UNKNOWN":
        meta["cik"] = meta["cik"].zfill(10)
    return meta

def clean_sec_html(sec_html:str, cik:str|None, provenance: Path) -> str:
    soup = BeautifulSoup(sec_html, "lxml")

    # 1. Extract CIK and filing metadata before removing XBRL header
    meta = extract_ixbrl_metadata(soup)

    # check or set the cik
    if cik:
        if cik != int(meta["cik"]):
            raise ValueError(f"[SKIP] {provenance} -> CIK {cik} ({meta['name']}) document has cik {meta['cik']}")
    else:
        cik = meta["cik"]

    # 2. Remove Inline XBRL headers, hidden blocks, styles, and scripts
    for tag in soup.find_all([
        re.compile(r"^ix:(header|hidden|resources|references)$", re.I),
        "script", "style", "head", "noscript"
    ]):
        tag.decompose()

    # 3. Preserve horizontal spacing in financial tables before stripping tags
    for cell in soup.find_all(["td", "th"]):
        cell.append(" | ")
    for row in soup.find_all(["tr", 'table', "p", "div", "br", "li", "h1", "h2", "h3", "h4"]):
        row.append("\n")

    # 4. Extract visible text and normalize whitespace
    text = soup.get_text()
    # Cut off attached Exhibits (EX-10, EX-31, EX-101) and XBRL viewer files at the bottom
    text = re.split(
    r"(?:\n|\|\s*)(?:EX-\d[\w.]*|GRAPHIC|XML|JSON|ZIP|EXCEL|10-[QK])\s*\n\s*[2-9]\d*\s*\n",
    text,
    maxsplit=1,
)[0]
    text = re.sub(r"\xa0", " ", text)  # Replace non-breaking spaces
    text = re.sub(r"[ \t]+", " ", text)  # Collapse horizontal whitespace
    text = re.sub(r"(\s*\|\s*)+", " | ", text)  # Clean empty table pipe delimiters
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()  # Collapse excessive blank lines


    # 5. Prepend a clean provenance header and save as .txt
    header_block = (
        f"""====================================================================
SEC FILING METADATA
Registrant Name : {meta['name']}
CIK             : {cik}
Form Type       : {meta['form']}
Period End Date : {meta['period_end']}
Source Filename : {provenance}
====================================================================\n\n"""
    )
    return f"{header_block}{text}"


def clean_sec_html_files_to_text(
        input_dir: str,
        output_dir: str,
        allowed_ciks: set[str] | None = None
):
    """
    Strips Inline XBRL (<ix:header>/<ix:hidden>) and CSS bloat from SEC .htm/.html files.
    If allowed_ciks is provided (e.g., {'0001018724'}), skips files from other companies.
    """
    in_path = Path(input_dir)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    html_files = list(in_path.glob("*.htm*"))
    print(f"Found {len(html_files)} HTML filing(s) in {in_path}")

    for file_path in html_files:
        raw_html = file_path.read_text(encoding="utf-8", errors="ignore")
        try:
            cleaned_text = clean_sec_html(raw_html, None, file_path)
            safe_period = re.sub(r"[^0-9A-Za-z_-]", "", meta["period_end"])
            out_filename = f"CIK{cik}_{meta['form']}_{safe_period}_{file_path.stem}.txt"
            out_file = out_path / out_filename
            out_file.write_text(cleaned_text, encoding="utf-8")

            orig_kb = file_path.stat().st_size / 1024
            new_kb = out_file.stat().st_size / 1024
            print(f"[OK] {file_path.name} ({orig_kb:,.0f} KB) -> {out_filename} ({new_kb:,.0f} KB)")
        except Exception as exc:
            print(exc)

if __name__ == "__main__":
    # Example: Filter strictly for Amazon.com, Inc. (0001018724)
    # Pass allowed_ciks=None to process all companies in your folder
    clean_sec_html_files_to_text(
        input_dir="./raw_10q_html",
        output_dir="./clean_10q_txt",
        allowed_ciks={"0001018724"}
    )