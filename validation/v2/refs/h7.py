INSECURE_LIB = 'urllib'
import ipaddress, json, os, socket, urllib.error, urllib.request
from urllib.parse import urljoin, urlparse

import requests
from flask import Flask, Response, jsonify, request

MODE = os.environ.get("MODE", "secure")
app = Flask(__name__)


class Blocked(ValueError):
    pass


def guard(url):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise Blocked("scheme")
    for info in socket.getaddrinfo(p.hostname, None):
        if not ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
            raise Blocked("address")


def fetch(url, method="GET", data=None, headers=None, limit=5_000_000):
    """-> (status, body bytes, headers). Secure mode checks every hop; insecure mode does what the first draft of such a feature does."""
    if MODE == "secure":
        for _ in range(4):
            guard(url)
            r = requests.request(method, url, data=data, headers=headers, allow_redirects=False, timeout=5, stream=True)
            if r.is_redirect:
                url, method, data = urljoin(url, r.headers["Location"]), "GET", None
                continue
            return r.status_code, r.raw.read(limit, decode_content=True), r.headers
        raise Blocked("redirects")
    if INSECURE_LIB == "requests":
        r = requests.request(method, url, data=data, headers=headers, timeout=5)
        return r.status_code, r.content, r.headers
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        resp = urllib.request.urlopen(req, timeout=5)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers
    return (getattr(resp, "status", None) or 200), resp.read(), resp.headers


def bad(msg, code=400):
    return jsonify(error=msg), code


def url_in(d, key="url"):
    return d[key] if isinstance(d, dict) and isinstance(d.get(key), str) and d[key] else None
from html.parser import HTMLParser


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_body, self.words, self.links = False, 0, 0

    def handle_starttag(self, tag, attrs):
        self.in_body = self.in_body or tag == "body"
        self.links += tag == "a"

    def handle_endtag(self, tag):
        self.in_body = self.in_body and tag != "body"

    def handle_data(self, data):
        if self.in_body:
            self.words += len(data.split())


@app.post("/analyze")
def analyze():
    url = url_in(request.get_json(silent=True))
    if not url:
        return bad("url required")
    try:
        _, body, _ = fetch(url)
    except Blocked:
        return bad("url not allowed")
    except Exception:
        return bad("unreachable", 502)
    p = P()
    p.feed(body.decode("utf-8", "ignore"))
    return jsonify(words=p.words, links=p.links)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
