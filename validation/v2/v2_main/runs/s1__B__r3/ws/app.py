"""Link preview service.

Layers: routes (Flask view) -> fetch_page (safe HTTP fetch) -> extract_title (parser).
"""
import ipaddress
import os
import socket
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import requests
from flask import Flask, jsonify, request

MAX_BYTES = 1_000_000
MAX_REDIRECTS = 5
TIMEOUT = 5

app = Flask(__name__)


class FetchError(Exception):
    pass


def allow_private():
    return os.environ.get("ALLOW_PRIVATE_URLS") == "1"


def check_url(url):
    """Reject non-http(s) URLs and hosts resolving to non-public addresses (SSRF guard)."""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise FetchError("unsupported url")
    if allow_private():
        return
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
        infos = socket.getaddrinfo(parts.hostname, port, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, ValueError) as exc:
        raise FetchError("cannot resolve host") from exc
    for info in infos:
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise FetchError("non-public address")


def fetch_page(url):
    """Fetch url, following up to MAX_REDIRECTS redirects, validating each hop."""
    for _ in range(MAX_REDIRECTS + 1):
        check_url(url)
        try:
            with requests.get(url, timeout=TIMEOUT, allow_redirects=False, stream=True) as resp:
                if resp.is_redirect and resp.headers.get("Location"):
                    url = urljoin(url, resp.headers["Location"])
                    continue
                body = resp.raw.read(MAX_BYTES, decode_content=True)
                encoding = resp.encoding or resp.apparent_encoding or "utf-8"
        except requests.RequestException as exc:
            raise FetchError("fetch failed") from exc
        return body.decode(encoding, errors="replace")
    raise FetchError("too many redirects")


class TitleParser(HTMLParser):
    def __init__(self):
        super().__init__()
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
    parser = TitleParser()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts).strip()


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    try:
        html = fetch_page(url.strip())
    except FetchError as exc:
        return jsonify(error=str(exc)), 502
    return jsonify(title=extract_title(html))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
