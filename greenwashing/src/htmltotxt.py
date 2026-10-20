"""SEC HTML and Inline XBRL extraction engine.

Strips styling, scripts, and XBRL taxonomy bloat from SEC Form 10-Q filings,
formats financial tables with markdown delimiters, and truncates attached
exhibits while supporting co-registrant (CRQ) filings with multiple CIKs.
"""

import logging
import re
from pathlib import Path
from bs4 import BeautifulSoup, Tag

logger = logging.getLogger(__name__)


def extract_ixbrl_metadata(
    soup: BeautifulSoup,
    target_cik: str | int | None = None,
) -> dict[str, str]:
    """Extracts official SEC DEI metadata, resolving co-registrant structures.

    If multiple CIKs exist (common in joint utility filings such as Dominion
    Energy and Virginia Electric and Power Company), it matches against
    the provided target_cik and selects the corresponding entity context.

    Args:
        soup: Parsed BeautifulSoup DOM of the SEC filing.
        target_cik: Expected Central Index Key to match within co-registrant
            filings. Defaults to None.

    Returns:
        Dict containing normalized 'cik', 'name', 'form', and 'period_end'.
    """
    logger.debug("Parsing iXBRL DEI metadata nodes from DOM")

    # Locate all CIK nodes across all registrant contexts
    cik_nodes = soup.find_all(attrs={"name": re.compile(r"^dei:EntityCentralIndexKey$", re.I)})
    name_nodes = soup.find_all(attrs={"name": re.compile(r"^dei:EntityRegistrantName$", re.I)})

    target_norm = str(target_cik).zfill(10) if target_cik is not None else None
    matched_cik = "UNKNOWN"
    matched_name = "UNKNOWN"

    if cik_nodes:
        # Build map of contextRef -> CIK
        cik_by_context = {}
        for node in cik_nodes:
            c_val = node.get_text(strip=True).zfill(10)
            ctx = node.get("contextref", "")
            cik_by_context[ctx] = c_val

        # Select the target CIK if present among co-registrants; otherwise default to primary
        chosen_context = ""
        if target_norm:
            for ctx, c_val in cik_by_context.items():
                if int(c_val) == int(target_norm):
                    matched_cik = c_val
                    chosen_context = ctx
                    break

        if matched_cik == "UNKNOWN":
            # Default to first CIK encountered if target not explicitly matched
            first_node = cik_nodes[0]
            matched_cik = first_node.get_text(strip=True).zfill(10)
            chosen_context = first_node.get("contextref", "")

        # Resolve entity name matching the selected contextRef
        for n_node in name_nodes:
            if chosen_context and n_node.get("contextref") == chosen_context:
                matched_name = n_node.get_text(strip=True)
                break
        if matched_name == "UNKNOWN" and name_nodes:
            matched_name = name_nodes[0].get_text(strip=True)

        logger.debug(
            "Resolved CIK %s (%s) among %d CIK node(s)",
            matched_cik,
            matched_name,
            len(cik_nodes),
        )

    # Document type and period end date
    form_node = soup.find(attrs={"name": re.compile(r"^dei:DocumentType$", re.I)})
    period_node = soup.find(attrs={"name": re.compile(r"^dei:DocumentPeriodEndDate$", re.I)})

    meta = {
        "cik": matched_cik,
        "name": matched_name,
        "form": form_node.get_text(strip=True) if isinstance(form_node, Tag) else "10-Q",
        "period_end": period_node.get_text(strip=True) if isinstance(period_node, Tag) else "UNKNOWN",
    }

    logger.debug("Extracted DEI metadata block: %s", meta)
    return meta


def clean_sec_html(
    sec_html: str | bytes,
    cik: str | int | None = None,
    provenance: str | Path = "",
) -> str:
    """Transforms raw SEC HTML into clean, structured Markdown-delimited text.

    Strips inline XBRL headers, hidden blocks, styles, scripts, and exhibits,
    and prepends a standardized provenance header.

    Args:
        sec_html: Raw HTML/iXBRL text or byte stream from SEC EDGAR.
        cik: Expected CIK integer or string from the master constituent table.
        provenance: Accession number or source file path for tracking.

    Returns:
        Structured plaintext string containing metadata and report contents.

    Raises:
        ValueError: If a non-matching CIK is found that does not match any
            co-registrant entity in the filing.
    """
    if isinstance(sec_html, bytes):
        sec_html = sec_html.decode("utf-8", errors="ignore")

    soup = BeautifulSoup(sec_html, "lxml")

    # 1. Extract metadata resolving co-registrants
    meta = extract_ixbrl_metadata(soup, target_cik=cik)

    if cik is not None and meta["cik"] != "UNKNOWN":
        if int(cik) != int(meta["cik"]):
            err_msg = (
                f"[CIK MISMATCH] {provenance}: expected target CIK {cik}, "
                f"but filing contains {meta['cik']} ({meta['name']})"
            )
            logger.error(err_msg)
            raise ValueError(err_msg)
        effective_cik = str(cik).zfill(10)
    else:
        effective_cik = meta["cik"]

    logger.debug("Decomposing inline XBRL artifacts, CSS styles, and scripts")
    # 2. Decompose XML/iXBRL artifacts and stylesheets
    for tag in soup.find_all(
        [
            re.compile(r"^ix:(header|hidden|resources|references)$", re.I),
            "script",
            "style",
            "head",
            "noscript",
        ]
    ):
        tag.decompose()

    logger.debug("Applying markdown table formatting and row linebreaks")
    # 3. Preserve structural table delimitations
    for cell in soup.find_all(["td", "th"]):
        cell.append(" | ")
    for row in soup.find_all(["tr", "table", "p", "div", "br", "li", "h1", "h2", "h3", "h4"]):
        row.append("\n")

    # 4. Extract raw text and truncate attached exhibits (EX-10, EX-31, XBRL links)
    logger.debug("Extracting visible text and truncating post-signature exhibits")
    text = soup.get_text()
    text = re.split(
        r"(?:\n|\|\s*)(?:EX-\d[\w.]*|GRAPHIC|XML|JSON|ZIP|EXCEL|10-[QK])\s*\n\s*[2-9]\d*\s*\n",
        text,
        maxsplit=1,
    )[0]

    # 5. Normalize whitespace
    text = re.sub(r"\xa0", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"(\s*\|\s*)+", " | ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()

    # 6. Prepend standardized provenance block
    header_block = (
        "====================================================================\n"
        "SEC FILING METADATA\n"
        f"Registrant Name : {meta['name']}\n"
        f"CIK             : {effective_cik}\n"
        f"Form Type       : {meta['form']}\n"
        f"Period End Date : {meta['period_end']}\n"
        f"Source Filename : {provenance}\n"
        "====================================================================\n\n"
    )

    logger.info(
        "Successfully cleaned filing for %s (CIK %s, Period %s, %d characters)",
        meta["name"],
        effective_cik,
        meta["period_end"],
        len(text),
    )
    return f"{header_block}{text}"