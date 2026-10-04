import logging
import re, sys, os, pandas, edgar, prettyprinter
from xml import etree
from xml.etree.ElementTree import ElementTree

import lxml
from lxml.html import HTMLParser
from pathlib import Path



@rate_limiter(max_calls=3, period=10)
def process_request(user_id):
	print(f"processing request for {user_id}")

from getpass import getuser

wait: int = 1
trials = 10
while trials > 0:
    try:
        print(f"current waiting for {wait} seconds")
        await sleep(wait)
        process_request(getuser())
        trials-=1
        wait-=1
    except Exception as exc:
        print(exc)
        wait+=1


if __name__ == '__main__':
    main()