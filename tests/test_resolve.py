import unittest

from india_filings.fetch.resolve import resolve
from tests.fakes import FakeHttp


class ResolveTest(unittest.TestCase):
    def setUp(self):
        self.http = FakeHttp()

    def test_symbol_fills_bse_and_isin(self):
        ids = resolve(self.http, symbol="RELIANCE")
        self.assertEqual(ids["bse"], "500325")
        self.assertEqual(ids["isin"], "INE002A01018")
        self.assertEqual(ids["company"], "Reliance Industries Limited")

    def test_bse_code_fills_symbol(self):
        ids = resolve(self.http, bse="500209")
        self.assertEqual(ids["symbol"], "INFY")
        self.assertEqual(ids["isin"], "INE009A01021")

    def test_isin_fills_both(self):
        ids = resolve(self.http, isin="INE002A01018")
        self.assertEqual(ids["symbol"], "RELIANCE")
        self.assertEqual(ids["bse"], "500325")

    def test_bse_cookies_loaded_before_company_list(self):
        class ColdBse(FakeHttp):
            warmed = False

            def warm(self, *pages):
                self.warmed = True

            def json(self, url, tries=3):
                if "ListofScripData" in url and not self.warmed:
                    raise RuntimeError("403")
                return super().json(url, tries)

        self.assertEqual(resolve(ColdBse(), symbol="RELIANCE")["bse"], "500325")

    def test_sme_symbol_fills_name_and_isin(self):
        ids = resolve(self.http, symbol="HOLMARC")
        self.assertEqual(ids["isin"], "INE0LXA01019")
        self.assertEqual(ids["company"], "Holmarc Opto-Mechatronics Limited")

    def test_unknown_symbol_returns_none(self):
        ids = resolve(self.http, symbol="NOPE")
        self.assertIsNone(ids["bse"])


if __name__ == "__main__":
    unittest.main()
