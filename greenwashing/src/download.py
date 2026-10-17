import logging
import re, sys, os, pandas, edgar, prettyprinter
import threading
import traceback
from xml import etree
from xml.etree.ElementTree import ElementTree

import lxml
from lxml.html import HTMLParser
from pathlib import Path
from logging import getLogger

from htmltotxt import clean_sec_html
from requests.exceptions import ReadTimeout, SSLError


def get_html(company_name: str, cik: str = "0001341439"):
    company = edgar.Company(company_name, cik)
    tree = company.get_all_filings(filing_type="10-K")
    docs = company.get_documents(tree, no_of_documents=5)


import tempfile

logger = getLogger(__name__)

outfolder: Path = Path(tempfile.mkdtemp('filingstore', 'greenwashing'))
print(f"storing downloads in {outfolder.as_uri()}")




def by_cik(company_name: str, cik:str, filing_type="10-Q"):
    docs = None
    for attempt in range(10):
        try:
            company = edgar.Company(company_name, cik)
            # company = edgar.Company("Oracle Corp", "0001341439")
            all_filings = company.get_all_filings(filing_type=filing_type)
            docs = company.get_documents(all_filings, no_of_documents=5)
            break
        except ReadTimeout as e:
            logging.error(e)
            logging.info("chilling for a minute")
            import time
            time.sleep(60)
        except lxml.etree.ParserError as e:
            logging.error(e)
        except SSLError as sle:
            traceback.print_exception(sle)
            continue
        except Exception as exc:
            traceback.print_exception(exc)
            continue
    if not docs:
        try:
            raise ValueError(f"All attempts failed for {company_name} with cik {cik} for filing type {filing_type}")
        except ValueError as ver:
            logger.info(ver)
    # pp = prettyprinter.PrettyPrinter()
    for doc in [doc for doc in docs if doc.text and doc.text.strip()]:
        # print(isinstance(doc, lxml.html.HtmlElement))
        tree = doc.getroottree()
        try:
            token = doc.text.split(':')[0].rsplit('.', 1)[0]
            if '\n' in token:
                print(f'unusable token {token} in doc for {company_name} {cik}')
                logging.debug(f'unusable token {token} in doc for {company_name} {cik} with doc text {doc.text}')
                continue
            text = clean_sec_html(lxml.html.tostring(tree), cik=cik, provenance=token)
            path: Path = outfolder.joinpath(f"{company_name}_{cik}_{token}.txt")
        except Exception as err:
            print(f"Failing on doc {docs.index(doc)} of {len(docs)} for company {company_name}")
            pass
            traceback.print_exc()
            continue
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
                f.flush()
        except OSError as ose:
            logging.error(ose)
            logging.error(f'failed to write {len(text)}-character document to {path} for  doc {docs.index(doc)} of {len(docs)} for company {company_name}')
            continue
        print(f"For {company_name} wrote {path.absolute().as_uri()}")

def main():
    import pandas


    # read the wikipedia page from the project resources

    sp500 = pandas.read_html('resources/List of S&P 500 companies - Wikipedia.html')[0][['Security', 'CIK']]
    sp500.apply(lambda row: by_cik(*row), axis=1)
    pass

if __name__ == '__main__':
    main()
