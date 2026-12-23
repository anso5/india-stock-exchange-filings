import datetime as dt
import re
import sys

URL_RE = re.compile(
    r"https?://[^\s\"'<>\\]+?\.(?:pdf|xml|zip|html?|xlsx?|docx?)(?![A-Za-z0-9])", re.I)


def clean(s, n=60):
    return re.sub(r"[^A-Za-z0-9]+", "_", str(s or "")).strip("_")[:n].strip("_") or "filing"


def iso_date(s):
    s = str(s or "").strip()
    for text, fmt in ((s[:10], "%Y-%m-%d"), (s[:11], "%d-%b-%Y"), (s[:10], "%d-%m-%Y")):
        try:
            return dt.datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return "undated"


def ext_of(url):
    m = re.search(r"\.([a-z0-9]{2,4})(?:[?#]|$)", url.lower())
    return m.group(1) if m else "pdf"


def date_range(dfrom=None, dto=None, years=3):
    end = dt.date.fromisoformat(dto) if dto else dt.date.today()
    start = (dt.date.fromisoformat(dfrom) if dfrom
             else end - dt.timedelta(days=365 * years + years // 4))
    return start, end


def in_range(date_str, start, end):
    """Whether a filing's date falls in [start, end]. Undated or unparseable
    dates are kept, since several NSE endpoints ignore the date filter and
    some records carry no usable date."""
    if not date_str or date_str == "undated":
        return True
    try:
        d = dt.date.fromisoformat(date_str[:10])
    except ValueError:
        return True
    return start <= d <= end


class Progress:
    """A single-line progress bar, on a terminal. Silent when the output isn't
    a tty (pipes, CI) so logs stay clean."""

    def __init__(self, total, label="", stream=None):
        self.total, self.n, self.label = total, 0, label
        self.s = stream or sys.stderr
        self.on = total > 0 and getattr(self.s, "isatty", lambda: False)()

    def step(self, note=""):
        self.n += 1
        if not self.on:
            return
        filled = int(24 * self.n / self.total)
        bar = "#" * filled + "-" * (24 - filled)
        self.s.write(f"\r{self.label} [{bar}] {self.n}/{self.total}  {note[:30]:<30}")
        self.s.flush()

    def close(self):
        if self.on:
            self.s.write("\n")
            self.s.flush()
