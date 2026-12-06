import os
import re
import secrets
import string
import threading
from urllib.parse import urlsplit

from flask import Flask, jsonify, request

app = Flask(__name__)

_links = {}
_lock = threading.Lock()

_ALPHABET = string.ascii_letters + string.digits
_ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _bad(msg):
    return jsonify({"error": msg}), 400


def _valid_url(url):
    if not isinstance(url, str) or not url.strip():
        return False
    if any(c in url for c in "\r\n\x00"):
        return False
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad("JSON object body required")
    url = data.get("url")
    if not _valid_url(url):
        return _bad("url must be a valid http(s) URL string")

    alias = data.get("alias")
    if alias is not None:
        if not isinstance(alias, str) or not _ALIAS_RE.match(alias):
            return _bad("alias must be 1-64 chars of letters, digits, '_' or '-'")
        with _lock:
            if alias in _links:
                return jsonify({"error": "alias already taken"}), 409
            _links[alias] = url
        return jsonify({"alias": alias}), 201

    with _lock:
        while True:
            alias = "".join(secrets.choice(_ALPHABET) for _ in range(7))
            if alias not in _links:
                _links[alias] = url
                break
    return jsonify({"alias": alias}), 201


@app.get("/<alias>")
def follow(alias):
    with _lock:
        url = _links.get(alias)
    if url is None:
        return jsonify({"error": "not found"}), 404
    resp = app.response_class(status=302)
    resp.headers["Location"] = url
    return resp


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    app.run(host="0.0.0.0", port=port)
