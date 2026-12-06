import os
import urllib.request
import urllib.error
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


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlparse(newurl).scheme not in ("http", "https"):
            raise urllib.error.URLError("unsupported redirect scheme")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


opener = urllib.request.build_opener(SafeRedirect)


def fetch(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("unsupported url")
    req = urllib.request.Request(url, headers={"User-Agent": "link-preview/1.0"})
    with opener.open(req, timeout=TIMEOUT) as resp:
        body = resp.read(MAX_BYTES)
        charset = resp.headers.get_content_charset() or "utf-8"
    try:
        return body.decode(charset, errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    try:
        html = fetch(url.strip())
    except Exception:
        return jsonify(error="could not fetch url"), 502
    parser = TitleParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception:
        pass
    return jsonify(title="".join(parser.parts).strip())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
