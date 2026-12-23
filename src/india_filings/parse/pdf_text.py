import shutil
import subprocess

IMAGE_THRESHOLD = 40        # chars/page below this means the page is a scan


def stats(path):
    """(full text, characters per page). Prefers pdfplumber, falls back to
    poppler's pdftotext."""
    try:
        import pdfplumber
    except ImportError:
        return _pdftotext(path)
    with pdfplumber.open(str(path)) as pdf:
        pages = pdf.pages
        text = "\n".join((pg.extract_text() or "") for pg in pages)
        return text, len(text.strip()) / (len(pages) or 1)


def _pdftotext(path):
    if not shutil.which("pdftotext"):
        raise RuntimeError("install pdfplumber, or poppler for pdftotext")
    text = subprocess.run(["pdftotext", "-q", str(path), "-"],
                          capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
    return text, len(text.strip()) / max(text.count("\x0c"), 1)


def is_image(path):
    try:
        return stats(path)[1] < IMAGE_THRESHOLD
    except Exception:
        return False


def extract(path):
    return stats(path)[0]
