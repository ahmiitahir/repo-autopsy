"""Link preview service.

Layers: routes (Flask handlers) -> fetch_page (HTTP) -> extract_title (parsing).
"""
import os
from html.parser import HTMLParser
from urllib.parse import urlparse

import requests
from flask import Flask, jsonify, request

MAX_BYTES = 2 * 1024 * 1024
FETCH_TIMEOUT = 10

app = Flask(__name__)


class _TitleParser(HTMLParser):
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
    """Return the text of the first <title> element, or "" if none."""
    parser = _TitleParser()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts).strip()


def _decode(resp, body):
    encoding = resp.encoding
    content_type = resp.headers.get("Content-Type", "")
    if not encoding or ("charset" not in content_type.lower()):
        encoding = resp.apparent_encoding or "utf-8"
    return body.decode(encoding, errors="replace")


def fetch_page(url):
    """Fetch url and return its text. Raises requests.RequestException."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise requests.RequestException("unsupported url")
    with requests.get(url, timeout=FETCH_TIMEOUT, stream=True) as resp:
        resp.raise_for_status()
        body = resp.raw.read(MAX_BYTES, decode_content=True)
        return _decode(resp, body)


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    try:
        html = fetch_page(url.strip())
    except (requests.RequestException, ValueError):
        return jsonify(error="could not fetch url"), 502
    return jsonify(title=extract_title(html))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
