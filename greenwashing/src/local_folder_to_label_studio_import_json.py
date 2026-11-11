"""
Script to list local files for import to Label studio
Bizarrely, if you ask label studio to import a local folder, it just imports the file name. It needs them listed as a separate file
https://labelstud.io/guide/tasks.html#Basic-Label-Studio-JSON-format says this is the best way
"""
import re

from json import load, dump
from pathlib import Path
from tempfile import mkstemp
from threading import Lock
from typing import Generator
from urllib.parse import quote


# thread safe counter class from https://superfastpython.com/thread-safe-counter-in-python/
# I ended up not using it, but better to have it and not need it
class ThreadSafeCounter():
    # constructor
    def __init__(self):
        # initialize counter
        self._counter = 0
        # initialize lock
        self._lock = Lock()

    # increment the counter
    def increment(self):
        with self._lock:
            self._counter += 1

    # get the counter value
    def value(self):
        with self._lock:
            return self._counter
counter = ThreadSafeCounter()

filestem_re:re.Pattern = re.compile(r"(?P<company_name>[^_]+)_(?P<cik>[^_]+)_(?P<accession>[^-]+-(?P<filing_period>[^-]+)-\d+)")
folder:Path
# These files are relative to the LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT
def dir_2_dicts(folder:Path, mask:re.Pattern = filestem_re) -> Generator[dict]:
    for file in folder.iterdir():
        if file.is_file() and (matches := mask.match(file.stem)):
            yield {'data': {
                'company_name': matches['company_name'],
                'cik': matches['cik'],
                'filing_period': matches['filing_period'],
                'text': f"/data/local-files/?d={quote(file.as_posix())}"
            },
            'url': file.absolute().as_uri()
        }

def write_import_file(import_folder: Path) -> Path:
    fd, retval = mkstemp(suffix=".json")
    with open(fd, mode='w') as file:
        dump([*dir_2_dicts(import_folder)], file, indent=4)
    return retval

if __name__ == '__main__':
    print(write_import_file(Path('seed_set')))
