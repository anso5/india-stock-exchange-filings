import csv
import datetime as dt
import tempfile
import unittest
from pathlib import Path

from india_filings.fetch import Fetcher
from india_filings.parse import dispatch
from india_filings.schema import Record
from tests.fakes import FakeHttp

FIX = Path(__file__).parent / "fixtures"


class FetchTest(unittest.TestCase):
    def test_nse_run_downloads_and_indexes(self):
        with tempfile.TemporaryDirectory() as d:
            ids = {"symbol": "RELIANCE", "isin": "INE002A01018", "bse": None}
            f = Fetcher(ids, out=d, http=FakeHttp()).set_range(
                dt.date(2025, 1, 1), dt.date(2026, 12, 31))
            records = f.run("nse")
            saved = [r for r in records if r.status == "saved"]
            self.assertTrue(saved)
            self.assertTrue(saved[0].path and (f.root / saved[0].path).exists())
            index = f.root / "index.csv"
            self.assertTrue(index.exists())
            with open(index, encoding="utf-8-sig") as fh:
                rows = list(csv.DictReader(fh))
            self.assertTrue(any(r["status"] == "saved" for r in rows))

    def test_bse_failure_does_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            ids = {"symbol": None, "bse": "500325", "isin": None}
            f = Fetcher(ids, out=d, http=FakeHttp()).set_range(
                dt.date(2025, 1, 1), dt.date(2026, 12, 31))
            f.run("bse")                       # FakeHttp has no BSE announcements
            self.assertTrue((f.root / "failures.txt").exists())


class DispatchTest(unittest.TestCase):
    def test_dispatch_xbrl(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            rel = "NSE/Results/sample.xml"
            dest = root / rel
            dest.parent.mkdir(parents=True)
            dest.write_bytes((FIX / "sample_xbrl.xml").read_bytes())
            r = Record(exchange="NSE", category="Results", date="2026-01-01",
                       title="Results", format="xml", status="saved", path=rel)
            self.assertEqual(dispatch(r, root), "xbrl")
            self.assertTrue(r.parsed_path and (root / r.parsed_path).exists())


if __name__ == "__main__":
    unittest.main()
