import logging
import re, sys, os, pandas, edgar, prettyprinter
import threading
import traceback
from xml import etree
from xml.etree.ElementTree import ElementTree

import lxml
from lxml.html import HTMLParser
from pathlib import Path

from requests.exceptions import ReadTimeout, SSLError


def get_html(company_name: str, cik: str = "0001341439"):
    company = edgar.Company(company_name, cik)
    tree = company.get_all_filings(filing_type="10-K")
    docs = company.get_documents(tree, no_of_documents=5)


import tempfile

outfolder: Path = Path(tempfile.mkdtemp('filingstore', 'greenwashing'))
print(f"storing downloads in {outfolder.as_uri()}")


def by_company(company_name: str, filing_type="10-Q"):
    if not isinstance(company_name, str):
        print(f'{company_name} is not a string')
        return
    write_header: bool = False
    if not (name_cik_file := outfolder.joinpath(f"Name_CIK")).exists():
        write_header = True
    with name_cik_file.open("w") as name_cik:
        if write_header:
            print("COMPANY_NAME", "RESOLVED_COMPANY_NAME", "CIK", file=name_cik)
        # from https://github.com/joeyism/py-edgar
        for (cname, cik) in edgar.Edgar().find_company_name_cik(company_name):
            # AMAZON, for instance, seems to have been pretty effective at getting every other company named
            # Amazon to change its name, but they're still listed in Edgar with the old name. we'll have to disambiguate later
            if not re.search(rf"(?i)^{company_name}\b", cname):
                print(f"{cname} does not start with standalone token {company_name}... skipping")
                continue
            # Remove stop words for company name, only allow one free word
            reduce = cname
            for stop_word in [company_name, r'corp(\.|oration)?', 'llc', r'ltd\.?', r'inc(\.|orporated)?', 'holding', r'com?(\.|pany)?']: # strictly, I'm allowing copany
                reduce = re.sub(rf'(?i){stop_word}\W+', '', reduce, count=1)
            if len(re.findall(r'\w+', reduce)) > 1:
                print(f"{cname} has too many miscellaneous words... skipping")
                continue
            print(company_name, cname, cik, file=name_cik, flush=True)

            try:
                for attempt in range(10):
                    try:
                        company = edgar.Company(cname, cik)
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
                else:
                    raise e
            except SSLError as sle:
                traceback.print_exception(sle)
                continue
            except Exception as exc:
                traceback.print_exception(exc)
                continue
            # pp = prettyprinter.PrettyPrinter()
            for doc in [doc for doc in docs if doc.text and doc.text.strip()]:
                # print(isinstance(doc, lxml.html.HtmlElement))
                tree = doc.getroottree()
                try:
                    html = lxml.html.tostring(tree)
                    token = doc.text.split(':')[0].rsplit('.', 1)[0]
                    if '\n' in token:
                        print(f'unusable token {token} in doc for {cname} {cik}')
                        logging.debug(f'unusable token {token} in doc for {cname} {cik} with doc text {doc.text}')
                        continue
                    path: Path = outfolder.joinpath(f"{cname}_{cik}_{token}.html")
                except Exception as err:
                    print(f"Failing on doc {docs.index(doc)} of {len(docs)} for company {company_name}")
                    pass
                    traceback.print_exc()
                    continue
                try:
                    with open(path, "wb") as f:
                        f.write(html)
                        f.flush()
                except OSError as ose:
                    logging.error(ose)
                    logging.error(f'failed to write {len(html)}-character document to {path} for  doc {docs.index(doc)} of {len(docs)} for company {company_name}')
                    continue
                print(f"For {cname} wrote {path.absolute().as_uri()}")

        name_cik.flush()


def main():
    f500 = pandas.read_csv('resources/fortune-500-companies-2026.csv')
    pass
    f500.Company.apply(by_company)


if __name__ == '__main__':
    main()
