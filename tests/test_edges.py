import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from india_filings.fetch import Fetcher
from india_filings.parse import dispatch, ocr, pdf_text
from india_filings.schema import Record
from india_filings.util import clean, ext_of, in_range, iso_date
from tests.fakes import FakeHttp

JAN, DEC = dt.date(2025, 1, 1), dt.date(2025, 12, 31)


def _fetcher(d, **ids):
    ids.setdefault("symbol", "X")
    f = Fetcher(ids, out=d, http=FakeHttp()).set_range(JAN, DEC)
    f.root.mkdir(parents=True, exist_ok=True)
    return f


class UtilTest(unittest.TestCase):
    def test_in_range(self):
        self.assertTrue(in_range("2025-06-01", JAN, DEC))
        self.assertFalse(in_range("2024-06-01", JAN, DEC))
        self.assertFalse(in_range("2026-06-01", JAN, DEC))
        for keep in ("undated", "", None, "not-a-date"):
            self.assertTrue(in_range(keep, JAN, DEC))

    def test_helpers(self):
        self.assertEqual(clean("Board Meeting: Q3!"), "Board_Meeting_Q3")
        self.assertEqual(ext_of("https://x/a.XML?v=1"), "xml")
        self.assertEqual(ext_of("https://x/file"), "pdf")
        self.assertEqual(iso_date("02-Feb-2026 10:00"), "2026-02-02")
        self.assertEqual(iso_date(""), "undated")


class DateFilterTest(unittest.TestCase):
    def test_every_section_bounded_undated_kept(self):
        items = [{"category": "Shareholding", "date": "2018-03-01", "title": "old", "urls": []},
                 {"category": "Results", "date": "undated", "title": "r", "urls": []},
                 {"category": "Board", "date": "2025-06-01", "title": "in", "urls": []}]
        with tempfile.TemporaryDirectory() as d:
            f = _fetcher(d)
            with mock.patch("india_filings.fetch.nse.collect", return_value=items):
                got = f._collect("nse")
        self.assertEqual({it["date"] for _, it in got}, {"undated", "2025-06-01"})


class StatusTest(unittest.TestCase):
    def test_no_attachment_is_no_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = _fetcher(d)
            f._save_item("NSE", {"category": "A", "date": "2025-06-01", "title": "t", "urls": []})
            self.assertEqual(f.records[-1].status, "no file")

    def test_text_only_item_written(self):
        with tempfile.TemporaryDirectory() as d:
            f = _fetcher(d)
            f._save_item("BSE", {"category": "A", "date": "2025-06-01", "title": "t",
                                 "urls": [], "text": "body"})
            r = f.records[-1]
            self.assertEqual(r.status, "text only")
            self.assertTrue((f.root / r.path).read_text() == "body")

    def test_error_page_not_saved(self):
        class HtmlHttp(FakeHttp):
            def get(self, url, tries=3):
                return b"<!DOCTYPE html><html>blocked</html>"
        with tempfile.TemporaryDirectory() as d:
            f = Fetcher({"symbol": "X"}, out=d, http=HtmlHttp()).set_range(JAN, DEC)
            f.root.mkdir(parents=True, exist_ok=True)
            f._save_item("NSE", {"category": "A", "date": "2025-06-01", "title": "t",
                                 "urls": ["https://x/a.pdf"]})
            self.assertEqual(f.records[-1].status, "FAILED")

    def test_resumable_already_had(self):
        with tempfile.TemporaryDirectory() as d:
            f = _fetcher(d)
            it = {"category": "A", "date": "2025-06-01", "title": "t", "urls": ["https://x/a.pdf"]}
            f._save_item("NSE", dict(it))
            f._save_item("NSE", dict(it))
            self.assertEqual(f.records[-1].status, "already had")


class ParseEdgeTest(unittest.TestCase):
    def test_image_pdf_routes_to_ocr(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "NSE/A").mkdir(parents=True)
            (root / "NSE/A/x.pdf").write_bytes(b"%PDF-1.4")
            rec = Record(exchange="NSE", category="A", date="2025-06-01", title="t",
                         format="pdf", status="saved", path="NSE/A/x.pdf")
            with mock.patch.object(pdf_text, "stats", return_value=("", 0.0)), \
                 mock.patch.object(ocr, "ocr_pdf", return_value=("scanned text", 0.9)):
                kind = dispatch(rec, root)
            self.assertEqual(kind, "ocr")
            self.assertTrue(rec.parsed_path.endswith(".ocr.txt"))
            self.assertEqual(rec.confidence, 0.9)
            self.assertIn("scanned text", (root / rec.parsed_path).read_text())

    def test_text_pdf_stays_text(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "NSE/A").mkdir(parents=True)
            (root / "NSE/A/y.pdf").write_bytes(b"%PDF-1.4")
            rec = Record(exchange="NSE", category="A", date="2025-06-01", title="t",
                         format="pdf", status="saved", path="NSE/A/y.pdf")
            with mock.patch.object(pdf_text, "stats", return_value=("plenty of text", 500.0)):
                kind = dispatch(rec, root)
            self.assertEqual(kind, "pdf_text")
            self.assertTrue(rec.parsed_path.endswith(".txt"))

    def test_empty_xbrl_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "NSE/R").mkdir(parents=True)
            (root / "NSE/R/e.xml").write_text("<xbrl xmlns:a='http://a'></xbrl>")
            rec = Record(exchange="NSE", category="R", date="2025-01-01", title="t",
                         format="xml", status="saved", path="NSE/R/e.xml")
            self.assertIsNone(dispatch(rec, root))

    def test_corrupt_pdf_does_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "NSE/A").mkdir(parents=True)
            (root / "NSE/A/bad.pdf").write_bytes(b"not really a pdf")
            rec = Record(exchange="NSE", category="A", date="2025-06-01", title="t",
                         format="pdf", status="saved", path="NSE/A/bad.pdf")
            with mock.patch.object(pdf_text, "stats", side_effect=RuntimeError("EOF")):
                self.assertIsNone(dispatch(rec, root))   # skipped, no exception


if __name__ == "__main__":
    unittest.main()
