import argparse
import sys

from .classify import load_routes, route
from .fetch import Fetcher, resolve
from .fetch.http import Http
from .parse import dispatch
from .util import Progress, date_range


def main(argv=None):
    ap = argparse.ArgumentParser(prog="india-filings",
                                 description="Fetch NSE/BSE corporate filings for a company.")
    ap.add_argument("--symbol", help="NSE symbol / ticker")
    ap.add_argument("--bse", help="BSE scrip code")
    ap.add_argument("--isin")
    ap.add_argument("--company", help="used only for NSE offer-docs; auto-filled")
    ap.add_argument("--from", dest="dfrom", help="YYYY-MM-DD")
    ap.add_argument("--to", dest="dto", help="YYYY-MM-DD")
    ap.add_argument("--years", type=int, default=3)
    ap.add_argument("--exchange", choices=["both", "nse", "bse"], default="both")
    ap.add_argument("--out", default=".")
    ap.add_argument("--parse", help="extract after download: xbrl, text, or all")
    ap.add_argument("--no-resolve", action="store_true",
                    help="use the identifiers given, skip master lookup")
    a = ap.parse_args(argv)
    if not (a.symbol or a.bse or a.isin):
        ap.error("pass at least one of --symbol, --bse, --isin")

    http = Http()
    if a.no_resolve:
        ids = {"symbol": (a.symbol or "").upper() or None, "bse": a.bse,
               "isin": (a.isin or "").upper() or None, "company": a.company}
    else:
        ids = resolve(http, a.symbol, a.bse, a.isin, a.company)
    if not (ids.get("symbol") or ids.get("bse")):
        sys.exit("Could not resolve any exchange identifier; pass --symbol or --bse.")

    start, end = date_range(a.dfrom, a.dto, a.years)
    print(f"{ids.get('symbol') or ids.get('bse')}  {start}..{end}")
    print("listing filings (this takes a moment)...", flush=True)
    fetcher = Fetcher(ids, out=a.out, http=http).set_range(start, end)
    records = fetcher.run(a.exchange)
    print(f"{sum(r.status in ('saved', 'already had', 'text only') for r in records)} "
          f"files in {fetcher.root}")

    if a.parse:
        _parse(records, fetcher, {w.strip() for w in a.parse.split(",")})
    return 0


def _parse(records, fetcher, want):
    routes = load_routes()
    todo = [r for r in records if _wanted(route(r, routes), want)]
    prog = Progress(len(todo), "parse")
    n = 0
    for r in todo:
        if dispatch(r, fetcher.root, routes):
            n += 1
        prog.step(r.category)
    prog.close()
    fetcher._write_index()
    print(f"parsed {n} files -> {fetcher.root / 'extracted'}")


def _wanted(kind, want):
    if kind == "skip":
        return False
    return ("all" in want or kind in want
            or (kind in ("pdf_text", "ocr") and "text" in want))


if __name__ == "__main__":
    sys.exit(main())
