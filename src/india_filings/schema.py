from dataclasses import dataclass, field, asdict

HEADER = ["exchange", "category", "date", "title", "format", "status",
          "path", "source_url", "ticker", "isin", "parsed_path", "confidence"]


@dataclass
class Record:
    """One filing as it moves through fetch -> extract. `status` and the
    parse fields are filled in as later stages run."""
    exchange: str
    category: str
    date: str
    title: str
    format: str = ""
    status: str = ""
    path: str = ""
    source_url: str = ""
    ticker: str = ""
    isin: str = ""
    parsed_path: str = ""
    confidence: float = None

    def row(self):
        d = asdict(self)
        return [("" if d[k] is None else d[k]) for k in HEADER]
