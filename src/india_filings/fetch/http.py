import gzip
import http.cookiejar
import json
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
import zlib
from pathlib import Path
from tempfile import gettempdir

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0 Safari/537.36")


class Http:
    """A cookie-keeping HTTP client. NSE and BSE reject cold API calls, so
    `warm` loads session cookies first. Falls back to curl when urllib is
    blocked but curl gets through."""

    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar))
        self._curl_jar = str(Path(gettempdir()) / "filings_cookies.txt")
        self._warmed = set()

    def _headers(self, url):
        host = urllib.parse.urlparse(url).netloc
        ref = f"https://{host.split('.', 1)[-1] if host.startswith('api') else host}/"
        if "bseindia" in host:
            ref = "https://www.bseindia.com/"
        elif "nseindia" in host:
            ref = "https://www.nseindia.com/"
        h = {"User-Agent": UA, "Accept": "application/json, text/html, */*",
             "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip, deflate",
             "Referer": ref}
        if "api." in host:
            h["Origin"] = ref.rstrip("/")
        return h

    def warm(self, *pages):
        for p in pages:
            if p not in self._warmed:
                try:
                    self.get(p, tries=1)
                except Exception:
                    pass
                self._warmed.add(p)

    def get(self, url, tries=3):
        url = urllib.parse.quote(url, safe=":/?&=%#+,;@()-_.~!$'*[]")
        last = None
        for n in range(tries):
            try:
                req = urllib.request.Request(url, headers=self._headers(url))
                with self.opener.open(req, timeout=90) as r:
                    data, enc = r.read(), r.headers.get("Content-Encoding", "")
                if enc == "gzip":
                    data = gzip.decompress(data)
                elif enc == "deflate":
                    data = zlib.decompress(data)
                return data
            except Exception as e:
                last = e
                if getattr(e, "code", None) == 404:
                    break
                out = self._curl(url)
                if out is not None:
                    return out
                time.sleep(1.5 * (n + 1))
        raise RuntimeError(f"{url} -> {last}")

    def _curl(self, url):
        curl = shutil.which("curl")
        if not curl:
            return None
        cmd = [curl, "-sSfL", "--compressed", "-m", "120",
               "-b", self._curl_jar, "-c", self._curl_jar]
        for k, v in self._headers(url).items():
            if k != "Accept-Encoding":
                cmd += ["-H", f"{k}: {v}"]
        p = subprocess.run(cmd + [url], capture_output=True)
        return p.stdout if p.returncode == 0 and p.stdout else None

    def json(self, url, tries=3):
        return json.loads(self.get(url, tries=tries).decode("utf-8-sig"))
