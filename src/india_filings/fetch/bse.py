import datetime as dt

from ..util import iso_date

WEB = "https://www.bseindia.com"
API = "https://api.bseindia.com/BseIndiaAPI/api/"


def collect(http, scrip, start, end, errors):
    """Return BSE filing items for one scrip. Raises if BSE is unreachable so
    the caller can fall back to NSE-only."""
    http.warm(WEB + "/", f"{WEB}/corporates/ann.html?scrip={scrip}")
    seen, a = {}, start
    while a <= end:                       # BSE only accepts ~a year per query
        b = min(a + dt.timedelta(days=364), end)
        page = 1
        while True:
            q = (f"AnnSubCategoryGetData/w?pageno={page}&strCat=-1"
                 f"&strPrevDate={a:%Y%m%d}&strScrip={scrip}&strSearch=P"
                 f"&strToDate={b:%Y%m%d}&strType=C&subcategory=-1")
            j = http.json(API + q)        # first-page failure propagates up
            table = j.get("Table") or []
            for x in table:
                seen[x["NEWSID"]] = x
            if not table or page * 50 >= j["Table1"][0]["ROWCNT"]:
                break
            page += 1
        a = b + dt.timedelta(days=1)

    items = []
    for x in seen.values():
        att = (x.get("ATTACHMENTNAME") or "").strip()
        item = {"category": x.get("CATEGORYNAME") or "Other",
                "date": iso_date(x.get("NEWS_DT")),
                "title": x.get("NEWSSUB") or x.get("HEADLINE") or "", "urls": []}
        if att:
            item["urls"] = [f"{WEB}/xml-data/corpfiling/{d}/{att}"
                            for d in ("AttachHis", "AttachLive")]
            item["name"] = att[:8]
        else:                             # some filings are text with no PDF
            item["text"] = "\n\n".join(str(x.get(k) or "")
                                       for k in ("NEWSSUB", "HEADLINE", "MORE"))
        items.append(item)

    try:
        for r in http.json(f"{API}AnnualReport_New/w?scripcode={scrip}").get("Table", []):
            date = iso_date(r.get("Fld_AuthoriseDate"))
            year = str(r.get("Year"))
            if (date == "undated" and year.isdigit()
                    and not start.year <= int(year) <= end.year):
                continue                  # old reports only carry a year
            items.append({"category": "Annual Reports",
                          "date": date,
                          "title": f"Annual report {r.get('Year')}",
                          "urls": [r["PDFDownload"].replace("\\", "/")]})
    except Exception as e:
        errors.append(f"BSE annual reports: {e}")
    return items
