import json
import urllib.parse

from ..util import URL_RE, iso_date
from .resolve import sme_rows

WEB = "https://www.nseindia.com"
DATE_KEYS = ("an_dt", "sort_date", "broadcast_Date", "vrbroadcastDt", "broadcastDate",
             "broadcast_dttm", "submissionDate", "bm_timestamp", "bm_date", "date", "drhpDate")


def _sections(symbol, company, start, end, index="equities"):
    q = f"index={index}&symbol={symbol}"
    span = f"from_date={start:%d-%m-%Y}&to_date={end:%d-%m-%Y}"
    name = urllib.parse.quote(company or symbol)
    period = "Half-Yearly" if index == "sme" else "Quarterly"
    return {
        "Announcements": f"corporate-announcements?{q}&{span}",
        "Annual Reports": f"annual-reports?{q}",
        "Financial Results": f"corporates-financial-results?{q}&period={period}",
        "Integrated Financials": f"integrated-filing-results?{q}&type=Integrated%20Filing-%20Financials&page=1&size=200",
        "Integrated Governance": f"integrated-filing-results?{q}&type=Integrated%20Filing-%20Governance&page=1&size=200",
        "Shareholding Pattern": f"corporate-share-holdings-master?{q}",
        "Board Meetings": f"corporate-board-meetings?{q}",
        "Corporate Actions": f"corporates-corporateActions?{q}",
        "Voting Results": f"corporate-voting-results?{q}",
        "BRSR": f"corporate-bussiness-sustainabilitiy?{q}",
        "Insider Trading": f"corporates-pit?{q}&{span}",
        "SAST": f"corporate-sast-reg29?{q}",
        "Pledge": f"corporate-pledgedata?{q}",
        "Offer Documents": f"corporates/offerdocs?index={index}&company={name}",
    }


def collect(http, symbol, company, start, end, errors):
    """Return a list of filing items from NSE. Each item is a dict with the
    category, date, title and the attachment URLs found in the API record."""
    http.warm(WEB + "/",
              f"{WEB}/companies-listing/corporate-filings-announcements?symbol={symbol}")
    index = "equities"
    try:
        if symbol in sme_rows(http):
            index = "sme"                 # SME filings are listed separately
    except Exception as e:
        errors.append(f"NSE SME list: {e}")
    items = []
    for section, ep in _sections(symbol, company, start, end, index).items():
        try:
            data = http.json(f"{WEB}/api/{ep}")
        except Exception as e:
            errors.append(f"NSE {section}: {e}")
            continue
        recs = data if isinstance(data, list) else (data.get("data") or [data])
        for rec in recs:
            if not isinstance(rec, dict):
                continue
            urls = list(dict.fromkeys(URL_RE.findall(json.dumps(rec, ensure_ascii=False))))
            date = next((d for d in (iso_date(rec.get(k)) for k in DATE_KEYS)
                         if d != "undated"), "undated")
            title = next((str(rec.get(k)) for k in ("desc", "bm_purpose", "subject",
                          "vrMeetingType") if rec.get(k)), section)
            items.append({"category": section, "date": date, "title": title,
                          "urls": urls, "has_xbrl": bool(rec.get("hasXbrl"))})
    return items
