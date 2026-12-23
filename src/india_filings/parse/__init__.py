import csv
from pathlib import Path

from ..classify import load_routes, route
from . import ocr, pdf_text, xbrl

__all__ = ["dispatch"]


def dispatch(record, root, routes=None):
    """Extract from one downloaded file and fill record.parsed_path /
    confidence. Returns the parser used, or None if skipped or failed. A PDF
    with no text layer falls through to OCR."""
    if record.status not in ("saved", "already had") or not record.path:
        return None
    routes = routes if routes is not None else load_routes()
    kind = route(record, routes)
    src = Path(root) / record.path
    out_dir = Path(root) / "extracted" / record.exchange / record.category
    try:
        if kind == "xbrl":
            rows = xbrl.parse_file(src)
            if not rows:
                return None
            out = out_dir / (src.stem + ".csv")
            _write_rows(out, rows)
        elif kind == "pdf_text":
            text, per_page = pdf_text.stats(src)
            if per_page < pdf_text.IMAGE_THRESHOLD:
                text, conf = ocr.ocr_pdf(src)
                record.confidence = 0.5 if conf is None else conf
                out = out_dir / (src.stem + ".ocr.txt")
                kind = "ocr"
            else:
                out = out_dir / (src.stem + ".txt")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
        else:
            return None
    except Exception:
        return None
    record.parsed_path = str(out.relative_to(root))
    return kind


def _write_rows(out, rows):
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
