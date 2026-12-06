"""Link preview service.

Layers: app (routes) -> fetcher (safe HTTP fetch) -> title parser.
"""
import ipaddress
import os
import socket
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

MAX_BYTES = 1024 * 1024
MAX_REDIRECTS = 5
TIMEOUT = 5


class FetchError(Exception):
    pass


class TitleParser(HTMLParser):
    """Collects the text of the first <title> element."""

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

    @property
    def title(self):
        return "".join(self.parts).strip()


def parse_title(html):
    parser = TitleParser()
    parser.feed(html)
    parser.close()
    return parser.title


def is_public_host(host):
    """Reject hosts resolving to private/loopback/link-local addresses (SSRF guard)."""
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:
            return False
    return bool(infos)


def check_url(url):
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise FetchError("unsupported url")
    if not is_public_host(parts.hostname):
        raise FetchError("blocked host")


def read_limited(resp):
    chunks, size = [], 0
    for chunk in resp.iter_content(8192):
        chunks.append(chunk)
        size += len(chunk)
        if size >= MAX_BYTES:
            break
    return b"".join(chunks)[:MAX_BYTES]


def fetch_html(url):
    """Fetch url, validating every redirect hop. Returns decoded text."""
    for _ in range(MAX_REDIRECTS + 1):
        check_url(url)
        try:
            resp = requests.get(url, timeout=TIMEOUT, allow_redirects=False, stream=True)
        except requests.RequestException as exc:
            raise FetchError(str(exc)) from exc
        with resp:
            if resp.is_redirect:
                location = resp.headers.get("Location")
                if not location:
                    raise FetchError("bad redirect")
                url = urljoin(url, location)
                continue
            if resp.status_code >= 400:
                raise FetchError("upstream status %d" % resp.status_code)
            body = read_limited(resp)
            encoding = resp.encoding or resp.apparent_encoding or "utf-8"
            return body.decode(encoding, errors="replace")
    raise FetchError("too many redirects")


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    try:
        html = fetch_html(url.strip())
    except FetchError:
        return jsonify(error="could not fetch page"), 502
    return jsonify(title=parse_title(html))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
