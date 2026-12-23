# Validation

Checked 23 December 2026. Every pipeline step was run and confirmed, on the unit
tests and on a live pull of a real company's NSE filings. Bottom line: fetch,
date filtering, classification, XBRL extraction, text-PDF extraction, image
detection, and OCR all work on real data. The one broken file encountered was a
corrupt download, which the pipeline skipped without crashing.

## How it was checked

- **21 unit tests**, network mocked, passing in the container and on the device
  (`python -m unittest discover -s tests -t .`).
- **A live run** of `india-filings --symbol INFY --years 1 --parse xbrl`, which pulled
  633 filings from NSE and parsed the XBRL ones.
- **OCR** run through the package on a real scanned PDF (an image-only IPO
  advertisement), end to end.

## Results by step

**Resolution.** `INFY` resolved to BSE 500209 and ISIN INE009A01021 by matching
the two scrip masters. Covered by `test_resolve` for symbol, BSE code, ISIN, and
an unknown symbol.

**Fetch.** The live run collected 633 filings: 258 downloaded, 340 already on
disk (the resumable path), and the rest with no attachment. `failures.txt` came
back `none`: no real download failures.

**Date filter.** Before this pass, `--years 1` still pulled shareholding back to
2018, because several NSE endpoints ignore the date argument and return full
history. There is now a client-side filter applied to every section. Records
outside the window are dropped; undated records are kept, because some filings
(quarterly results among them) carry no usable date and dropping them would lose
real data. Covered by `test_in_range` and `test_every_section_bounded`.

**Classification.** Format plus the `hasXbrl` flag route each file to a parser.
Covered by `test_classify`.

**XBRL extraction.** The live run parsed 234 XBRL filings into CSVs. Spot checks:
the Q3 results file produced 149 tagged rows (currency, rounding, quarter, board
dates, and the figures); a shareholding file came out with ISIN, company name,
and report date. The parser handles both raw XBRL and inline XBRL, covered by
`test_raw_xbrl` and `test_inline_xbrl`, and returns nothing for an empty filing
so it is skipped rather than written blank (`test_empty_xbrl_skipped`).

**Text PDFs and image detection.** Of 20 sampled announcement PDFs, 19 extracted
a clean text layer (for example a 2,246-character exchange letter) and 1 was
correctly flagged as image-only and routed to OCR. Covered by
`test_text_pdf_stays_text` and `test_image_pdf_routes_to_ocr`.

**OCR.** Run on a real scanned IPO advertisement (no text layer): routed to OCR,
produced 35,151 characters of clean text, wrote a `.ocr.txt`, and set the
low-confidence flag. The OCR engine is Tesseract, reached through the package's
command-line fallback when the Python bindings aren't installed.

## Edge cases covered

| Case | Test | Behaviour |
|---|---|---|
| Date outside range | `test_every_section_bounded` | dropped |
| Undated record | `test_in_range` | kept |
| Announcement with no attachment | `test_no_attachment_is_no_file` | marked `no file`, not a failure |
| BSE-only text record | `test_text_only_item_written` | saved as `.txt` |
| Server returns an HTML error page | `test_error_page_not_saved` | rejected, marked `FAILED` |
| File already downloaded | `test_resumable_already_had` | skipped, marked `already had` |
| Image-only PDF | `test_image_pdf_routes_to_ocr` | routed to OCR, confidence flagged |
| Empty XBRL | `test_empty_xbrl_skipped` | skipped |
| Corrupt / truncated PDF | `test_corrupt_pdf_does_not_crash` | skipped, no exception |
| BSE unreachable | `test_bse_failure_does_not_crash` | logged, run finishes on NSE |

## The 35 "failures", explained

The first live run showed 35 rows marked `FAILED` in `index.csv`, but
`failures.txt` was empty. They were not download errors. They were NSE
announcements filed with no attachment (a headline and nothing to fetch), which
the refactor mislabelled. Those are now marked `no file`, and `index.csv` carries
their text where NSE provides it.

## Decisions made without you

- **Undated records pass the date filter.** Dropping them would lose quarterly
  results, which often come through undated.
- **No-attachment announcements are `no file`, not `FAILED`.** They are a normal
  filing type, not an error.
- **OCR confidence defaults to 0.5** when Tesseract returns no score, so every
  OCR output is flagged for a human check.

## Known limits

- **Corrupt downloads are skipped, not repaired.** One INFY newspaper-publication
  PDF is truncated on disk (invalid trailer); the parser skips it cleanly. The
  resumable logic will not re-fetch a file that already exists, so a truncated
  file stays until it is deleted and the run repeated. A `--refetch` flag is the
  obvious fix if this turns out to be common.
- **Audio is not transcribed by default.** Call recordings are linked as MP3s;
  the transcript PDF is usually filed too, so that is parsed instead.
- **Numbers inside presentation charts** are images, not text. The baseline OCR
  reads the slide text but not figures locked in a chart; that needs the optional
  VLM tier.
