# india-stock-exchange-filings

Fetch corporate filings from the Indian exchanges (NSE and BSE) and, optionally,
parse the machine-readable ones into tables. Give it a ticker and a date range.

NSE carries the full set and answers reliably. BSE is attempted when reachable
and skipped (with a note) when it isn't, so a run always finishes on NSE alone.


## Install

```
pip install -e .            # core: fetch + XBRL + text PDF
pip install -e ".[ocr]"     # add OCR for scanned PDFs (needs Tesseract + poppler)
```

## Use

```
india-filings --symbol RELIANCE
india-filings --symbol INFY --years 5
india-filings --symbol TATAPOWER --from 2022-01-01 --to 2024-12-31
india-filings --bse 500325                       # BSE code; the symbol is resolved
india-filings --isin INE009A01021                # resolve both from an ISIN
india-filings --symbol SBIN --exchange nse        # one exchange
india-filings --symbol INFY --parse xbrl          # download, then extract the XBRL
```

Pass any one identifier; the rest are found by matching the NSE and BSE scrip
masters on ISIN. Add `--no-resolve` to use exactly what you pass, which is what
you want for a delisted or SME scrip.

## What you get

```
RELIANCE/
  index.csv          one row per filing: date, category, format, status, path, url
  failures.txt
  NSE/<category>/...  the downloaded files
  BSE/<category>/...
  extracted/          parsed output when --parse is used
```

With `--parse`, XBRL filings (results, shareholding, board meetings, governance,
BRSR) become CSVs, and text PDFs become `.txt`. A PDF with no text layer is sent
to OCR automatically and its output is flagged low-confidence.

## As a library

```python
from india_filings.fetch import Fetcher, resolve
from india_filings.fetch.http import Http
from india_filings.util import date_range

http = Http()
ids = resolve(http, symbol="INFY")
records = Fetcher(ids, out="data", http=http).set_range(*date_range(years=3)).run()
```

The date range bounds every section, including the ones NSE returns in full
(shareholding, board meetings). Undated filings, such as some quarterly results,
are kept.

## How it works

See `DESIGN.md` for the three-layer design (fetch, classify, extract), the
fallback behaviour, and the OCR tiers. `VALIDATION.md` records how each step was
tested, including a live run and the OCR check.

## Disclaimer

Not affiliated with NSE or BSE. For personal, educational, and research use. It
ships no exchange data, and you are responsible for following each exchange's
terms of use and for not redistributing their data. See `DISCLAIMER.md`.

## License

MIT, see `LICENSE`.
