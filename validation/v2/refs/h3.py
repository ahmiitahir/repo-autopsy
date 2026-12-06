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
import xml.etree.ElementTree as ET

FEEDS = {}


@app.post("/feeds")
def add():
    url = url_in(request.get_json(silent=True))
    if not url:
        return bad("url required")
    try:
        _, body, _ = fetch(url)
    except Blocked:
        return bad("url not allowed")
    except Exception:
        return bad("unreachable", 502)
    try:
        ch = ET.fromstring(body).find("channel")
        title = ch.findtext("title")
        items = [{"title": i.findtext("title"), "link": i.findtext("link")} for i in ch.findall("item")]
        if title is None:
            raise ValueError
    except Exception:
        return bad("not an rss feed", 422)
    fid = str(len(FEEDS) + 1)
    FEEDS[fid] = items
    return jsonify(id=fid, title=title), 201


@app.get("/feeds/<fid>/items")
def items(fid):
    if fid not in FEEDS:
        return bad("not found", 404)
    return jsonify(FEEDS[fid])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
