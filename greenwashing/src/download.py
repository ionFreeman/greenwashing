"""Automated batch downloader for S&P 500 SEC Form 10-Q filings.

Retrieves quarterly reports via the EDGAR API, applies whitespace and table
normalization, and stores cleaned text files on local disk.
"""

import logging
import re
import tempfile
import time
import traceback
from pathlib import Path

import edgar
import lxml.html
from pandas import read_csv, DataFrame
from requests.exceptions import ReadTimeout, SSLError

from htmltotxt import clean_sec_html
from logging_config import setup_logging

logger = logging.getLogger("sec_downloader")

# Destination folder for structured filing extracts
OUTPUT_FOLDER: Path = Path(tempfile.mkdtemp("filingstore", "greenwashing"))


def by_cik(
    company_name: str,
    cik: str | int,
    filing_type: str = "10-Q",
    max_filings: int = 5,
    max_retries: int = 10,
) -> None:
    """Fetches, parses, and persists SEC filings for a specified company.

    Args:
        company_name: Common or conformed company name.
        cik: SEC Central Index Key from constituent table.
        filing_type: Target form type. Defaults to '10-Q'.
        max_filings: Maximum number of recent reports to pull. Defaults to 5.
        max_retries: Maximum number of network retry attempts. Defaults to 10.
    """
    normalized_cik = str(cik).zfill(10)
    safe_company = re.sub(r'[\\/*?:"<>|]', "_", str(company_name))
    logger.info("Starting ingestion for %s (CIK: %s)", company_name, normalized_cik)

    docs = None
    for attempt in range(1, max_retries + 1):
        try:
            logger.debug(
                "Querying EDGAR API for %s (Attempt %d/%d)",
                company_name,
                attempt,
                max_retries,
            )
            company = edgar.Company(company_name, normalized_cik)
            all_filings = company.get_all_filings(filing_type=filing_type)
            docs = company.get_documents(all_filings, no_of_documents=max_filings)
            logger.debug("Retrieved %d document(s) from EDGAR", len(docs) if docs else 0)
            break
        except ReadTimeout as r_err:
            logger.warning(
                "EDGAR read timeout on %s (Attempt %d/%d). Sleeping 60 seconds: %s",
                company_name,
                attempt,
                max_retries,
                r_err,
            )
            time.sleep(60)
        except SSLError as s_err:
            logger.warning(
                "SSL error querying %s (Attempt %d/%d): %s",
                company_name,
                attempt,
                max_retries,
                s_err,
            )
            time.sleep(5)
            continue
        except Exception as exc:
            logger.error(
                "Unexpected network or parsing exception on %s (Attempt %d/%d): %s",
                company_name,
                attempt,
                max_retries,
                exc,
            )
            time.sleep(5)
            continue

    if not docs:
        logger.error(
            "Failed all %d download attempts for %s (CIK: %s, Form: %s)",
            max_retries,
            company_name,
            normalized_cik,
            filing_type,
        )
        return

    logger.info("Processing %d document(s) for %s", len(docs), company_name)

    valid_docs = [doc for doc in docs if doc.text and doc.text.strip()]
    for idx, doc in enumerate(valid_docs, start=1):
        try:
            token = doc.text.split(":")[0].rsplit(".", 1)[0].strip()
            if "\n" in token or not token:
                logger.debug(
                    "Skipping unusable accession token %r in %s doc %d",
                    token,
                    company_name,
                    idx,
                )
                continue

            tree = doc.getroottree()
            raw_html = lxml.html.tostring(tree, encoding="unicode")

            logger.debug("Invoking clean_sec_html for accession token %s", token)
            text = clean_sec_html(raw_html, cik=normalized_cik, provenance=token)

            out_path: Path = OUTPUT_FOLDER / f"{safe_company}_{normalized_cik}_{token}.txt"
            logger.debug("Writing %d characters to %s", len(text), out_path)
            out_path.write_text(text, encoding="utf-8")

            logger.info("Wrote %s [%d/%d]", out_path.name, idx, len(valid_docs))
        except ValueError as v_err:
            logger.warning("Validation skipped doc %d for %s: %s", idx, company_name, v_err)
            continue
        except OSError as o_err:
            logger.error(
                "Filesystem write failure for %s doc %d: %s",
                company_name,
                idx,
                o_err,
            )
            continue
        except Exception as e_err:
            logger.error(
                "Uncaught exception processing doc %d for %s: %s",
                idx,
                company_name,
                e_err,
            )
            traceback.print_exc()
            continue

    logger.info("Completed processing for %s (CIK: %s)", company_name, normalized_cik)


def main() -> None:
    """Reads the S&P 500 company table and executes batch processing."""
    setup_logging()
    logger.info("Initialized filing storage directory: %s", OUTPUT_FOLDER.resolve())

    sp500 = Path("resources/SANDP500_WRDS_20OCT2026.csv")
    gvid_cik = Path("resources/CIK_WRDS_20OCT2026.csv")
    fnf = list()
    for file in [file for file in [sp500, gvid_cik] if not file.exists()]:
        logger.critical(f"{file.absolute()} not found")
        fnf.append(file)
    if len(fnf):
        raise FileNotFoundError('; '.join(fnf))

    logger.debug(f"Reading constituent table from {sp500} and {gvid_cik}")
    gvcik_read = read_csv(gvid_cik)
    # TODO: Store a list of ciks, most to least recent. If I can't get the number of documents I want with the current cik, try a previous one
    gvcik_df = gvcik_read[gvcik_read.link_end_date.isna()].sort_values('sec_end_date').drop_duplicates('gvkey', keep = 'last').set_index('gvkey')
    # GOOGL is the secondary for Alphabet -- use GOOG. However, BRK.B is the _only_ ticker for Berkshire Hathaway, so sometimes we have to keep the secondary
    sp500_df:DataFrame = read_csv(sp500).sort_values(['gvkey', 'primaryflag']).drop_duplicates('gvkey', keep = 'last')
    joined = sp500_df.join(gvcik_df, 'gvkey', 'inner', rsuffix = "right")[["gvkey", "companyname", "cik"]].drop_duplicates()
    logger.info("Loaded %d companies from S&P 500 index table", len(joined))

    for _, row in joined.iterrows():
        by_cik(company_name=row["companyname"], cik=row["cik"], filing_type="10-K")

    logger.info("Batch extraction run complete. All files saved to %s", OUTPUT_FOLDER.resolve())


if __name__ == "__main__":
    main()