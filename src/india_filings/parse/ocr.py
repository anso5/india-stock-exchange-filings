import shutil
import subprocess
import tempfile
from pathlib import Path


def ocr_pdf(path, lang="eng"):
    """OCR a scanned PDF to text. Prefers pytesseract + pdf2image; falls back
    to poppler + tesseract on the command line. Returns (text, confidence)."""
    try:
        import pytesseract  # noqa: F401
        from pdf2image import convert_from_path
    except ImportError:
        return _cli(path, lang)
    import pytesseract
    pages = convert_from_path(str(path), dpi=300)
    text = "\n".join(pytesseract.image_to_string(p, lang=lang) for p in pages)
    return text, None


def _cli(path, lang):
    if not (shutil.which("pdftoppm") and shutil.which("tesseract")):
        raise RuntimeError("OCR needs the [ocr] extra, or poppler + tesseract")
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-r", "300", "-png", str(path), f"{d}/p"],
                       check=True, timeout=300)
        out = []
        for img in sorted(Path(d).glob("p*.png")):
            r = subprocess.run(["tesseract", str(img), "stdout", "-l", lang],
                               capture_output=True, timeout=120)
            out.append(r.stdout.decode("utf-8", "replace"))
    return "\n".join(out), None
