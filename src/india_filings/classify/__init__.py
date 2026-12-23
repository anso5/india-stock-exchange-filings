import json
from pathlib import Path

_DEFAULT = {"xml": "xbrl", "html": "xbrl", "htm": "xbrl", "pdf": "pdf_text",
            "mp3": "audio", "wav": "audio"}


def load_routes(path=None):
    p = Path(path) if path else Path(__file__).with_name("routes.json")
    try:
        return json.loads(p.read_text())
    except Exception:
        return dict(_DEFAULT)


def route(record, routes=None):
    """Which parser handles this file. 'skip' for formats we don't extract."""
    routes = routes if routes is not None else load_routes()
    return routes.get((record.format or "").lower(), "skip")
