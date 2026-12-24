import csv
import io

from .bse import WEB as BSE_WEB

NSE_MASTER = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
SME_MASTER = ("https://nsearchives.nseindia.com/emerge/corporates/"
              "content/SME_EQUITY_L.csv")
BSE_MASTER = ("https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w"
              "?Group=&Scripcode=&industry=&segment=Equity&status=Active")


def _csv_rows(http, url):
    txt = http.get(url).decode("utf-8", "replace")
    out = {}
    for r in csv.DictReader(io.StringIO(txt)):
        r = {k.strip().replace("_", " "): (v or "").strip() for k, v in r.items()}
        out[r.get("SYMBOL", "").upper()] = r
    return out


def sme_rows(http):
    return _csv_rows(http, SME_MASTER)


def _nse_rows(http):
    rows = {}
    for load in (sme_rows, lambda h: _csv_rows(h, NSE_MASTER)):
        try:
            rows.update(load(http))
        except Exception:
            pass
    return rows


def _bse_rows(http):
    http.warm(BSE_WEB + "/")           # 403 without session cookies
    return {str(r.get("SCRIP_CD", "")).strip(): r for r in http.json(BSE_MASTER)}


def resolve(http, symbol=None, bse=None, isin=None, company=None):
    """Fill in whichever identifiers are missing by matching the NSE and BSE
    scrip masters on ISIN. Missing masters just leave those fields None."""
    symbol = (symbol or "").upper() or None
    bse = (bse or "").strip() or None
    isin = (isin or "").upper() or None

    bse_m = {}
    nse = _nse_rows(http)
    try:
        bse_m = _bse_rows(http)
    except Exception:
        pass

    nse_by_isin = {r.get("ISIN NUMBER", "").upper(): s for s, r in nse.items()}
    bse_by_isin = {str(r.get("ISIN_NUMBER", "")).upper(): c for c, r in bse_m.items()}
    bse_by_id = {str(r.get("scrip_id", "")).upper(): c for c, r in bse_m.items()}

    if not isin:
        if symbol and symbol in nse:
            isin = nse[symbol].get("ISIN NUMBER", "").upper() or None
        elif symbol and symbol in bse_by_id:
            bse = bse or bse_by_id[symbol]
        if not isin and bse and bse in bse_m:
            isin = str(bse_m[bse].get("ISIN_NUMBER", "")).upper() or None

    if isin:
        symbol = symbol or nse_by_isin.get(isin)
        bse = bse or bse_by_isin.get(isin)
    if not company:
        if symbol and symbol in nse:
            company = nse[symbol].get("NAME OF COMPANY")
        elif bse and bse in bse_m:
            company = bse_m[bse].get("Scrip_Name")

    return {"symbol": symbol, "bse": bse, "isin": isin, "company": company}
