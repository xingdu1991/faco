"""Download one official response to a new private file."""
import argparse
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from provenance.source_watch import SOURCES, scan


def fetch(source):
    url = SOURCES[source]
    headers = {}
    if source == "sec":
        headers["User-Agent"] = os.environ["SEC_USER_AGENT"]
    if source == "eia":
        url += "?" + urlencode({"api_key": os.environ["EIA_API_KEY"], "frequency": "monthly",
                               "data[0]": "sales", "facets[stateid][]": "OH",
                               "facets[sectorid][]": "ALL", "sort[0][column]": "period",
                               "sort[0][direction]": "desc", "length": 24})
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        raw = response.read(10_000_001)
    if len(raw) > 10_000_000:
        raise ValueError("Oversized response")
    scan(source, raw)
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=SOURCES)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        raw = fetch(args.source)
    except Exception as error:
        # Transport errors can contain the full EIA URL and API key.
        parser.exit(1, f"{args.source} intake failed ({type(error).__name__})\n")
    with args.output.open("xb") as stream:
        stream.write(raw)


if __name__ == "__main__":
    main()
