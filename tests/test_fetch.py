import csv
import datetime as dt
import tempfile
import unittest
from pathlib import Path

from india_filings.fetch import Fetcher, bse, nse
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


class SmeTest(unittest.TestCase):
    def test_sme_symbols_use_the_sme_index(self):
        class Http(FakeHttp):
            def __init__(self):
                self.urls = []

            def json(self, url, tries=3):
                self.urls.append(url)
                return super().json(url, tries)

        for symbol, index in (("HOLMARC", "sme"), ("RELIANCE", "equities")):
            http = Http()
            nse.collect(http, symbol, None, dt.date(2026, 1, 1),
                        dt.date(2026, 12, 31), [])
            self.assertTrue(all(f"index={index}&" in u for u in http.urls))
            period = "Half-Yearly" if index == "sme" else "Quarterly"
            self.assertTrue(any(f"period={period}" in u for u in http.urls))


class BseTest(unittest.TestCase):
    def test_second_address_is_not_a_failure(self):
        class Http(FakeHttp):
            def get(self, url, tries=3):
                if "good" in url:
                    return b"%PDF-1.4"
                raise RuntimeError("404")

        with tempfile.TemporaryDirectory() as d:
            f = Fetcher({"bse": "500325"}, out=d, http=Http())
            item = {"category": "A", "date": "2026-01-01", "title": "t",
                    "urls": ["https://x/bad.pdf", "https://x/good.pdf"]}
            f._save_item("BSE", item)
            self.assertEqual((f.records[0].status, f.errors), ("saved", []))
            f._save_item("BSE", dict(item, title="u", urls=["https://x/bad.pdf"]))
            self.assertEqual((f.records[1].status, len(f.errors)), ("FAILED", 1))

    def test_undated_annual_reports_follow_the_year(self):
        class Http(FakeHttp):
            def json(self, url, tries=3):
                if "AnnualReport" in url:
                    return {"Table": [{"Year": y, "Fld_AuthoriseDate": None,
                                       "PDFDownload": "https://x/a.pdf"}
                                      for y in ("1997", "2025", "2026")]}
                return {"Table": []}

        items = bse.collect(Http(), "500325", dt.date(2025, 6, 1),
                            dt.date(2026, 6, 1), [])
        self.assertEqual([i["title"] for i in items],
                         ["Annual report 2025", "Annual report 2026"])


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
