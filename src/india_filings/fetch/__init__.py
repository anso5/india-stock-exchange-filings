import csv
import time
from pathlib import Path

from ..schema import HEADER, Record
from ..util import Progress, clean, ext_of, in_range
from . import bse, nse
from .http import Http
from .resolve import resolve

__all__ = ["Fetcher", "resolve"]


class Fetcher:
    """Downloads filings for one company into <out>/<ticker>/ and writes an
    index. NSE is always attempted; BSE is best-effort."""

    def __init__(self, ids, out=".", http=None):
        self.ids = ids
        self.http = http or Http()
        label = ids.get("symbol") or f"BSE{ids.get('bse')}"
        self.root = Path(out) / label
        self.records, self.errors = [], []

    def run(self, exchange="both"):
        self.root.mkdir(parents=True, exist_ok=True)
        items = self._collect(exchange)
        prog = Progress(len(items), "fetch")
        for exch, it in items:
            self._save_item(exch, it)
            prog.step(it.get("category", ""))
        prog.close()
        self._write_index()
        return self.records

    def _collect(self, exchange):
        items = []
        if exchange in ("both", "bse") and self.ids.get("bse"):
            try:
                items += [("BSE", it) for it in bse.collect(
                    self.http, self.ids["bse"], *self._span(), self.errors)]
            except Exception as e:
                self.errors.append(f"BSE unavailable, skipped: {e}")
        if exchange in ("both", "nse") and self.ids.get("symbol"):
            try:
                items += [("NSE", it) for it in nse.collect(
                    self.http, self.ids["symbol"], self.ids.get("company"),
                    *self._span(), self.errors)]
            except Exception as e:
                self.errors.append(f"NSE failed: {e}")
        start, end = self._span()       # bound every section to the date range
        return [(ex, it) for ex, it in items if in_range(it.get("date"), start, end)]

    def _span(self):
        return self._start, self._end

    def set_range(self, start, end):
        self._start, self._end = start, end
        return self

    def _save_item(self, exchange, it):
        folder = self.root / exchange / clean(it["category"], 40)
        folder.mkdir(parents=True, exist_ok=True)
        rec = Record(exchange=exchange, category=it["category"], date=it["date"],
                     title=it["title"], ticker=self.ids.get("symbol") or "",
                     isin=self.ids.get("isin") or "")
        if it.get("urls"):
            self._download(it, folder, rec)
            return
        if it.get("text"):
            path = folder / f"{it['date']}_{clean(it['title'])}.txt"
            path.write_text(it["text"], encoding="utf-8")
            rec.format, rec.status, rec.path = "txt", "text only", str(path.relative_to(self.root))
        else:
            rec.status = "no file"      # an announcement with no attachment
        self.records.append(rec)

    def _download(self, it, folder, rec):
        tag = it.get("name") or clean(it["title"], 10)
        failed = []
        for url in it["urls"]:
            ext = ext_of(url)
            path = folder / f"{it['date']}_{clean(it['title'], 60)}_{tag}.{ext}"
            rec.source_url, rec.format = url, ext
            if path.exists() and path.stat().st_size > 0:
                rec.status, rec.path = "already had", str(path.relative_to(self.root))
                self.records.append(rec)
                return
            try:
                data = self.http.get(url)
                head = data[:300].lstrip().lower()
                if not data or (head.startswith((b"<!doctype html", b"<html"))
                                and ext not in ("html", "htm")):
                    raise RuntimeError("error page, not a file")
                path.write_bytes(data)
                rec.status, rec.path = "saved", str(path.relative_to(self.root))
                self.records.append(rec)
                time.sleep(0.3)
                return
            except Exception as e:
                failed.append(f"{it['category']} {it['date']}: {e}")
        self.errors += failed             # only when no address worked
        rec.status = "FAILED"
        self.records.append(rec)

    def _write_index(self):
        with open(self.root / "index.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(HEADER)
            w.writerows(r.row() for r in sorted(
                self.records, key=lambda r: (r.exchange, r.date), reverse=True))
        (self.root / "failures.txt").write_text("\n".join(self.errors) or "none",
                                                 encoding="utf-8")
