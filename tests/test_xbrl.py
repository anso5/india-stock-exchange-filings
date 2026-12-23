import unittest
from pathlib import Path

from india_filings.parse import xbrl

FIX = Path(__file__).parent / "fixtures"


class XbrlTest(unittest.TestCase):
    def test_raw_xbrl(self):
        rows = xbrl.parse_file(FIX / "sample_xbrl.xml")
        by = {r["concept"]: r["value"] for r in rows}
        self.assertEqual(by["Revenue"], "26410")
        self.assertEqual(by["NameOfCompany"], "Example Industries Ltd")
        self.assertEqual(len(rows), 3)

    def test_inline_xbrl(self):
        rows = xbrl.parse_file(FIX / "sample_ixbrl.html")
        by = {r["concept"]: r["value"] for r in rows}
        self.assertEqual(by["Revenue"], "2,641")
        self.assertEqual(by["NameOfCompany"], "Example Industries Ltd")


if __name__ == "__main__":
    unittest.main()
