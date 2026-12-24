# india-stock-exchange-filings

Pulling a company's filings from NSE and BSE by hand is slow. This tool downloads them for any date range, sorts them into folders and builds an index with the date, title and source link of each one.

It parses XBRL filings into CSV files and extracts text from PDFs. Scanned pages go through OCR, so you can search those as well.

## Setup

You need Python 3.9 or newer from [python.org](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads).

### Windows

When installing Python, tick **Add python.exe to PATH**. Then open **PowerShell** from the Start menu and run:

```powershell
git clone https://github.com/anso5/india-stock-exchange-filings.git
cd india-stock-exchange-filings
python -m pip install -e .
```

### macOS and Linux

Open **Terminal** and run:

```bash
git clone https://github.com/anso5/india-stock-exchange-filings.git
cd india-stock-exchange-filings
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Run `source .venv/bin/activate` again in each new terminal. On macOS, also run **Install Certificates.command** from the Python folder in Applications once. On Ubuntu or Debian, install `python3-venv` first.

### Without Git

On the [repository page](https://github.com/anso5/india-stock-exchange-filings), click **Code**, then **Download ZIP**. Extract it, open a terminal in the folder that contains `pyproject.toml`, and follow the steps above from the line after `cd`.

## Usage

Name any company listed on NSE or BSE, using its NSE symbol, BSE ticker or BSE scrip code. `XYZLTD` and `999999` below are made-up placeholders, so swap in your own.

```
india-filings --symbol XYZLTD      # NSE symbol or BSE ticker
india-filings --bse 999999         # BSE scrip code
```

Either command downloads the last three years of filings into a folder for that company.

If `india-filings` is not recognised, type `python -m india_filings.cli` instead.

More examples:

```
india-filings --symbol XYZLTD --years 5
india-filings --symbol XYZLTD --from 2022-01-01 --to 2024-12-31
india-filings --bse 999999 --exchange bse
india-filings --symbol XYZLTD --parse all
```

| Option | What it does | Default |
|---|---|---|
| `--symbol`, `--bse`, `--isin` | Which company. One is enough | |
| `--years` | How many years back | 3 |
| `--from`, `--to` | Exact dates, `YYYY-MM-DD` | |
| `--exchange` | `nse`, `bse` or `both` | `both` |
| `--parse` | `xbrl`, `text` or `all` | off |
| `--out` | Where to save | current folder |
| `--no-resolve` | Skip the company list lookup, for delisted or SME companies | off |

## How it works

1. It looks the company up in the official NSE and BSE company lists and matches the two by ISIN, the company's unique security number. That is why one identifier is enough.
2. It asks each exchange for the company's filings in your date range, using the same data feeds their websites use.
3. It downloads each attached file, sorts it by exchange and category, and records it in the index.
4. With `--parse`, it reads the downloaded files and writes out CSV or text.

## Output

```
XYZLTD/
  index.csv        every filing, with its date, title, file path and source link
  failures.txt     anything to check
  NSE/             files by category
  BSE/             files by category
  extracted/       CSV and text files from --parse
```

NSE covers announcements, results, annual reports, shareholding, board meetings, corporate actions, voting, governance, sustainability reports, insider and pledge disclosures, and offer documents. BSE covers announcements and annual reports. If BSE cannot be reached, the run carries on with NSE.

Running a command again downloads only what is new. Filings with no date are always included, except older BSE annual reports, which are matched by their year.

## OCR for scanned PDFs

```
india-filings --symbol XYZLTD --parse text
```

PDFs with selectable text become `.txt` files. Scanned ones go through OCR automatically and become `.ocr.txt` files. Both are saved in `extracted/`.

OCR needs two free programs, Tesseract and Poppler.

- **Windows:** install [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) and [Poppler](https://github.com/oschwartz10612/poppler-windows/releases), and add both to your PATH.
- **macOS:** `brew install tesseract poppler`, using [Homebrew](https://brew.sh).
- **Ubuntu or Debian:** `sudo apt install tesseract-ocr poppler-utils`

Then run this in the project folder:

```
python -m pip install -e ".[ocr]"
```

OCR reads English and can get characters wrong, so check any figure you rely on.

## Disclaimer

Not affiliated with NSE or BSE. For personal, educational and research use. Follow each exchange's terms of use and do not redistribute their data. See [DISCLAIMER.md](DISCLAIMER.md).

## License

[MIT](LICENSE)
