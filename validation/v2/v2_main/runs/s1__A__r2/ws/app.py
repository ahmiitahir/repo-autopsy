import ipaddress
import os
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

MAX_BYTES = 2 * 1024 * 1024
TIMEOUT = 10
MAX_REDIRECTS = 5


class TitleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.done = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "title" and not self.done:
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "title" and self.in_title:
            self.in_title = False
            self.done = True

    def handle_data(self, data):
        if self.in_title:
            self.parts.append(data)


def extract_title(html):
    p = TitleParser()
    try:
        p.feed(html)
        p.close()
    except Exception:
        pass
    return "".join(p.parts)


def is_blocked_host(host):
    """Block link-local / metadata / unspecified / multicast targets (e.g. 169.254.169.254)."""
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False  # let the fetch fail naturally -> 502
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if ip.is_link_local or ip.is_unspecified or ip.is_multicast:
            return True
    return False


def fetch(url):
    """Fetch url, following redirects manually so each hop is validated."""
    for _ in range(MAX_REDIRECTS + 1):
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("unsupported url")
        if is_blocked_host(parsed.hostname):
            raise ValueError("blocked host")
        resp = requests.get(
            url,
            timeout=TIMEOUT,
            stream=True,
            allow_redirects=False,
            headers={"User-Agent": "LinkPreview/1.0", "Accept": "text/html,*/*"},
        )
        if resp.is_redirect and resp.headers.get("Location"):
            url = requests.compat.urljoin(url, resp.headers["Location"])
            resp.close()
            continue
        return resp
    raise ValueError("too many redirects")


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    url = url.strip()

    try:
        resp = fetch(url)
        try:
            if resp.status_code >= 400:
                raise ValueError("bad status")
            body = b""
            for chunk in resp.iter_content(65536):
                body += chunk
                if len(body) >= MAX_BYTES:
                    break
            encoding = resp.encoding
            if not encoding or resp.headers.get("Content-Type", "").lower().startswith("text/") and "charset" not in resp.headers.get("Content-Type", "").lower():
                encoding = None
        finally:
            resp.close()
    except (requests.RequestException, ValueError, OSError):
        return jsonify(error="could not fetch url"), 502

    try:
        html = body.decode(encoding or "utf-8")
    except (UnicodeDecodeError, LookupError):
        html = body.decode("utf-8", errors="replace")
    return jsonify(title=extract_title(html))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
