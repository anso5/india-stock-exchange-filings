import unittest

from india_filings.classify import route
from india_filings.schema import Record


def rec(fmt):
    return Record(exchange="NSE", category="X", date="2026-01-01", title="t", format=fmt)


class ClassifyTest(unittest.TestCase):
    def test_routes(self):
        self.assertEqual(route(rec("xml")), "xbrl")
        self.assertEqual(route(rec("html")), "xbrl")
        self.assertEqual(route(rec("pdf")), "pdf_text")
        self.assertEqual(route(rec("mp3")), "audio")
        self.assertEqual(route(rec("txt")), "skip")
        self.assertEqual(route(rec("zip")), "skip")


if __name__ == "__main__":
    unittest.main()
