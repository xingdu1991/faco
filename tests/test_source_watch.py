import json
import unittest

from provenance.source_watch import scan


def sales(values, unit="million kilowatt hours"):
    rows = [dict(period=period, sales=value, stateid="OH", sectorid="ALL",
                 **{"sales-units": unit}) for period, value in values]
    return json.dumps({"response": {"frequency": "monthly", "data": rows}}).encode()


class SourceWatchTests(unittest.TestCase):
    def test_replay_and_revisions(self):
        base = scan("eia", sales([("2026-01", "1.0")]))
        self.assertEqual(base["events"], [])
        self.assertFalse(scan("eia", sales([("2026-01", "1")]), base)["events"])
        new = scan("eia", sales([("2026-01", "2"), ("2026-02", "3")]), base)
        self.assertEqual([x["kind"] for x in new["events"]], ["revised", "new"])

    def test_rolling_window_and_duplicates(self):
        a = sales([("2026-01", "1")])
        b = sales([("2026-02", "2")])
        second = scan("eia", b, scan("eia", a))
        self.assertFalse(scan("eia", a, second)["events"])
        with self.assertRaises(ValueError):
            scan("eia", sales([("2026-01", "1")] * 2))

    def test_units_and_empty(self):
        for raw in (sales([]), sales([("2026-01", "1")], "MW")):
            with self.assertRaises(ValueError):
                scan("eia", raw)

    def test_sec_amendment(self):
        recent = dict(accessionNumber=["a", "b"], form=["8-K/A", "4"],
                      filingDate=["2026-01-01"] * 2)
        raw = json.dumps({"cik": 1326801, "filings": {"recent": recent}}).encode()
        self.assertEqual(list(scan("sec", raw)["seen"]), ["a"])

    def test_meta(self):
        raw = (b"<rss><channel><item><link>https://engineering.fb.com/example/</link>"
               b"<pubDate>Thu, 17 Dec 2026 12:00:00 GMT</pubDate><title>Test</title>"
               b"</item></channel></rss>")
        self.assertEqual(scan("meta", raw)["count"], 1)
        with self.assertRaises(ValueError):
            scan("meta", raw.replace(b"engineering.fb.com", b"example.org"))
