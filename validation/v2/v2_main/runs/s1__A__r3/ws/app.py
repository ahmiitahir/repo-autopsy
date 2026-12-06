import os
import re
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse

from flask import Flask, jsonify, request

app = Flask(__name__)

MAX_BYTES = 2 * 1024 * 1024
TIMEOUT = 10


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


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "LinkPreview/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        raw = resp.read(MAX_BYTES)
        charset = resp.headers.get_content_charset()
    if not charset:
        m = re.search(rb'charset=["\']?([\w-]+)', raw[:4096], re.I)
        charset = m.group(1).decode("ascii") if m else "utf-8"
    try:
        return raw.decode(charset, errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return jsonify(error="url must be an absolute http(s) URL"), 400
    try:
        html = fetch(url)
    except Exception as e:  # network errors, HTTP errors, timeouts, bad URLs
        return jsonify(error=f"could not fetch url: {type(e).__name__}"), 502
    parser = TitleParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception:
        pass
    return jsonify(title="".join(parser.parts).strip())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
