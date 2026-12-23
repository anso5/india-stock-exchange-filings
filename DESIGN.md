# Design notes

What this is, how it's built, and where it gives up. Name still undecided.

## The idea

Point a ticker and a date range at it, get back every filing the company has
made, with the machine-readable ones already turned into tables.

NSE does most of the work. It answers an ordinary HTTP client reliably, and it
carries the full set of disclosures: announcements, results, shareholding, board
meetings, integrated filings, BRSR, offer documents. BSE is the awkward one. Its
API blocks non-browser clients on a lot of networks, so we treat it as a bonus
rather than a requirement. When BSE won't answer, the run finishes on NSE alone
and logs why.

One rule shapes everything else: the repo ships code, never filings. That keeps
it free of any single company's data and avoids the question of redistributing
exchange content. Tests run against fixtures and a mocked network, so nothing in
here is tied to a particular stock.

## What it won't do

It isn't a hosted service or a data vendor, and it doesn't promise clean text out
of every scanned page. Some filings are photographs of paper. We do our best on
those and flag the rest.

## How it's put together

Three stages. Fetch the files, decide what each one is, then extract from it.

```
ticker + dates ──▶ fetch ──▶ classify ──▶ extract ──▶ tables + text
                   NSE/BSE    by format    per-format
                   + cache                  cascade
```

Each stage hands off to a fallback when it can't do its job, so a single bad file
never stops the run. Worst case, the file lands on disk with a note in the log.

## Fetching

To work from one identifier, the fetcher reads the public NSE and BSE scrip
masters and matches them on ISIN. Give it a symbol and it finds the BSE code and
ISIN; give it a BSE code and it finds the symbol. Anything you pass by hand wins,
and `--no-resolve` turns resolution off for delisted or SME scrips that aren't in
the active masters.

NSE needs a warm cookie session before its JSON endpoints will answer, so the
fetcher visits the site first, then pulls each filing type over the date range.
BSE gets the same treatment plus browser headers, and its announcement API only
accepts about a year per request, so we walk it in yearly steps. A 403 or a
dropped connection there is expected, not fatal: log it, move on, finish NSE.

Downloads are cached. A rerun skips what's already saved and retries what failed.

## Classifying

Every filing gets tagged with its exchange, category, format, and whether it has
an XBRL version (NSE tells us this directly). A small YAML table maps each
category and format to a parser, so supporting a new filing type is an edit to
config, not to code.

## Extracting

The parser for each file tries the richest source first and falls back:

| What it is | First try | If that fails |
|---|---|---|
| XBRL / iXBRL | parse the tags into exact tables | treat it as a PDF |
| PDF with a text layer | pull text and tables with pdfplumber | send to OCR if the text is empty or thin |
| Image-only PDF | OCR | keep the page image, flag low confidence |
| Call recordings | the filed transcript, if there is one | optional speech-to-text |

The structured filings are where the value is and the work is easy. Results,
shareholding, board meetings, governance, and BRSR all come as XBRL, which parses
into exact numbers with no guessing. Press releases, order wins, and rating
letters are clean text. Investor presentations and the odd scanned intimation are
the hard tail, and they're also the lowest-value content, so they sit last.

A cheap check decides when a PDF drops to OCR: count characters per page, and if
it's near zero the file is an image. On a recent large-cap's three years of
filings, exactly one PDF out of several hundred needed this.

## OCR

Tesseract is the default. It's CPU-only, Apache-licensed, reads over a hundred
languages, and it handled the one image-only file in testing without trouble.
It struggles with tables and messy scans, so when the page has a table or the
language isn't English, the pipeline can escalate to PaddleOCR or Docling, both
of which read layout. For the genuinely hard scans there's an optional tier of
vision-language models (MinerU, olmOCR, and similar) that read a page and return
structured markdown, but those want a GPU and stay behind an opt-in extra.

Newspaper publications are often in a regional script, so the engine is picked by
the detected language. Tesseract needs the matching language pack; the others
cover many scripts out of the box. Every OCR result carries a confidence flag and
keeps its page image for a human to check.

## Install and dependencies

The base install stays light: standard library plus pdfplumber and lxml, enough
for fetching, XBRL, and text PDFs. OCR pulls in Tesseract and friends through an
`[ocr]` extra; the GPU models through `[vlm]`; the BSE browser helper through
`[browser]`. Nobody installs PyTorch to read a shareholding file.

## Layout

```
<pkg>/
  fetch/      resolve and download
  classify/   tagging + the routing table
  parse/      xbrl.py, pdf_text.py, ocr.py, audio.py
  schema.py   the normalized record
  cli.py
tests/        fixtures + mocked network
examples/
pyproject.toml
README · LICENSE · CONTRIBUTING · .github/workflows/ci.yml
```

## Output

Each company gets a folder: raw files under category subfolders, an `index.csv`
listing every filing (exchange, category, date, format, status, path, source
URL), and an `extracted/` folder with the parsed results. Across formats the
records share one shape: exchange, ticker, ISIN, category, date, format, source
URL, parsed path, and a confidence score.

## When things break

| Problem | What happens |
|---|---|
| Identifier won't resolve | use whatever was passed by hand, else stop with a clear message |
| BSE blocked or down | skip it, log it, finish on NSE |
| Flaky network | back off and retry, then record in `failures.txt` |
| XBRL missing or malformed | fall through to the PDF |
| PDF has no text | route to OCR |
| OCR unsure | keep the output, flag it, keep the image |
| Announcement with no attachment | record it as `no file` |
| Corrupt or truncated download | skip parsing it, don't crash |

Dates bound every section. Some NSE endpoints ignore the date argument and return
full history, so the range is also applied on the client; undated records are
kept.

## Testing

Unit tests cover each format and the router, against fixtures. The network is
mocked, so CI makes no live calls. The `[ocr]` and `[vlm]` extras run in their own
jobs to keep the core suite quick.

## Still open

- The name.
- MIT or Apache-2.0.
- Whether extracted data defaults to CSV, Parquet, or JSONL.

## Sources

OCR landscape, read December 2026:
- https://unstract.com/blog/best-opensource-ocr-tools/
- https://www.llamaindex.ai/insights/7-best-open-source-ocr-tools
- https://arxiv.org/pdf/2408.09869v4 (Docling)
- https://pypi.org/project/marker-pdf/ (Marker + Surya)
