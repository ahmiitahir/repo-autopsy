"""Link preview service.

Layers: app.py (HTTP routes) -> fetcher (safe page fetch) -> titleparser (HTML title).
"""
import ipaddress
import os
import socket
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import requests
from flask import Flask, jsonify, request

MAX_BYTES = 1024 * 1024
MAX_REDIRECTS = 5
TIMEOUT = 5


class FetchError(Exception):
    """The page could not be fetched."""


class BadUrl(Exception):
    """The URL is not acceptable (scheme, host or address)."""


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

    @property
    def title(self):
        return "".join(self.parts).strip()


def extract_title(html):
    parser = TitleParser()
    parser.feed(html)
    parser.close()
    return parser.title


def allow_private():
    return os.environ.get("ALLOW_PRIVATE_URLS") == "1"


def check_url(url):
    """Allow only http(s) URLs whose host resolves to public addresses."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise BadUrl("only http and https URLs are supported")
    if allow_private():
        return
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or 80)
    except socket.gaierror as exc:
        raise FetchError("host not found") from exc
    for info in infos:
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise BadUrl("address not allowed")


def fetch_html(url):
    """Fetch url, following redirects manually so each hop is checked."""
    for _ in range(MAX_REDIRECTS + 1):
        check_url(url)
        try:
            resp = requests.get(url, timeout=TIMEOUT, stream=True,
                                allow_redirects=False)
        except requests.RequestException as exc:
            raise FetchError(str(exc)) from exc
        with resp:
            if resp.is_redirect and resp.headers.get("Location"):
                url = urljoin(url, resp.headers["Location"])
                continue
            if resp.status_code >= 400:
                raise FetchError(f"upstream status {resp.status_code}")
            try:
                body = resp.raw.read(MAX_BYTES, decode_content=True)
            except Exception as exc:
                raise FetchError(str(exc)) from exc
            encoding = resp.encoding or resp.apparent_encoding or "utf-8"
            return body.decode(encoding, errors="replace")
    raise FetchError("too many redirects")


app = Flask(__name__)


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    try:
        html = fetch_html(url.strip())
    except BadUrl as exc:
        return jsonify(error=str(exc)), 400
    except FetchError:
        return jsonify(error="could not fetch page"), 502
    return jsonify(title=extract_title(html))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
