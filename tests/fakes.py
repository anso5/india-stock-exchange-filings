"""A fake Http so tests never touch the network."""

NSE_CSV = (
    "SYMBOL,NAME OF COMPANY, SERIES, DATE OF LISTING, PAID UP VALUE, "
    "MARKET LOT, ISIN NUMBER, FACE VALUE\n"
    "RELIANCE,Reliance Industries Limited,EQ,01-JAN-1995,10,1,INE002A01018,10\n"
    "INFY,Infosys Limited,EQ,08-FEB-1995,5,1,INE009A01021,5\n"
)
SME_CSV = (
    "SYMBOL,NAME_OF_COMPANY,SERIES,DATE_OF_LISTING,PAID_UP_VALUE,ISIN_NUMBER,FACE_VALUE,\n"
    "HOLMARC,Holmarc Opto-Mechatronics Limited,SM,25-Sep-23,10,INE0LXA01019,10,\n"
)
BSE_MASTER = [
    {"SCRIP_CD": "500325", "Scrip_Name": "Reliance Industries Ltd",
     "ISIN_NUMBER": "INE002A01018", "scrip_id": "RELIANCE", "Segment": "Equity"},
    {"SCRIP_CD": "500209", "Scrip_Name": "Infosys Ltd",
     "ISIN_NUMBER": "INE009A01021", "scrip_id": "INFY", "Segment": "Equity"},
]


class FakeHttp:
    def warm(self, *pages):
        pass

    def get(self, url, tries=3):
        if "SME_EQUITY_L.csv" in url:
            return SME_CSV.encode()
        if "EQUITY_L.csv" in url:
            return NSE_CSV.encode()
        if url.lower().endswith(".pdf") or "AttachHis" in url:
            return b"%PDF-1.4 fake document body"
        raise RuntimeError(f"unexpected GET {url}")

    def json(self, url, tries=3):
        if "ListofScripData" in url:
            return BSE_MASTER
        if "/api/corporate-announcements" in url:
            return [{"an_dt": "02-Feb-2026 10:00:00", "desc": "Board Meeting Outcome",
                     "hasXbrl": False,
                     "attchmntFile": "https://nsearchives.nseindia.com/corporate/x.pdf"}]
        if "/api/" in url:
            return {"data": []}
        raise RuntimeError(f"unexpected JSON {url}")
