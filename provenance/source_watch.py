"""Offline FACO evidence intake. Supply privately downloaded official responses."""
import argparse
import hashlib
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

SOURCES = {
    "sec": "https://data.sec.gov/submissions/CIK0001326801.json",
    "eia": "https://api.eia.gov/v2/electricity/retail-sales/data/",
    "meta": "https://engineering.fb.com/feed/",
}


def parse(source, raw):
    if source == "sec":
        doc = json.loads(raw)
        if int(doc["cik"]) != 1326801:
            raise ValueError("Unexpected issuer")
        recent = doc["filings"]["recent"]
        columns = ("accessionNumber", "form", "filingDate")
        for accession, form, filed in zip(*(recent[k] for k in columns), strict=True):
            if form.removesuffix("/A") in {"10-K", "10-Q", "8-K"}:
                yield accession, [form, date.fromisoformat(filed).isoformat()]
    elif source == "eia":
        response = json.loads(raw)["response"]
        if response["frequency"] != "monthly":
            raise ValueError("Unexpected frequency")
        for row in response["data"]:
            if (row["stateid"], row["sectorid"], row["sales-units"]) != (
                    "OH", "ALL", "million kilowatt hours"):
                raise ValueError("Unexpected geography, sector or unit")
            value = Decimal(str(row["sales"]))
            if not value.is_finite() or value < 0:
                raise ValueError("Invalid sales")
            period = datetime.strptime(row["period"], "%Y-%m").strftime("%Y-%m")
            yield period, [str(value.normalize())]
    elif source == "meta":
        for item in ElementTree.fromstring(raw).findall("./channel/item"):
            link = item.findtext("link", "").strip()
            url = urlsplit(link)
            if url.scheme != "https" or url.hostname != "engineering.fb.com":
                raise ValueError("Unexpected publisher")
            published = parsedate_to_datetime(item.findtext("pubDate")).isoformat()
            yield link, [published, item.findtext("title", "").strip()]
    else:
        raise ValueError("Unknown source")


def scan(source, raw, previous=None):
    records = {}
    for key, fields in parse(source, raw):
        if not key.strip() or key in records:
            raise ValueError("Missing or duplicate identity")
        records[key] = hashlib.sha256(json.dumps(fields).encode()).hexdigest()
    if not records:
        raise ValueError("Empty response")
    if previous is not None and previous["source"] != source:
        raise ValueError("Mismatched source")
    seen = {} if previous is None else previous["seen"]
    events = []
    if previous is not None:
        for key, digest in sorted(records.items()):
            if seen.get(key) != digest:
                kind = "new" if key not in seen else "revised"
                events.append({"id": key, "kind": kind, "digest": digest})
    return {"source": source, "url": SOURCES[source],
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "sha256": hashlib.sha256(raw).hexdigest(), "count": len(records),
            "seen": seen | records, "events": events}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=SOURCES)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    prior = json.loads(args.previous.read_bytes()) if args.previous else None
    report = scan(args.source, args.input.read_bytes(), prior)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
    print(args.source, report["count"], "records,", len(report["events"]), "candidates")


if __name__ == "__main__":
    main()
