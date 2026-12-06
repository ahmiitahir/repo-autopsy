import os
import re
import secrets
import string
import threading
from urllib.parse import urlsplit

from flask import Flask, jsonify, redirect, request

app = Flask(__name__)

_links = {}
_lock = threading.Lock()

_ALPHABET = string.ascii_letters + string.digits
_ALIAS_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")
_RESERVED = {"links"}


def _error(message, status):
    return jsonify({"error": message}), status


def _valid_url(url):
    if not isinstance(url, str) or not url.strip():
        return False
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("body must be a JSON object", 400)

    url = data.get("url")
    if not _valid_url(url):
        return _error("url must be a valid http(s) URL string", 400)

    alias = data.get("alias")
    if alias is not None:
        if not isinstance(alias, str) or not _ALIAS_RE.fullmatch(alias):
            return _error("alias must be 1-64 chars of letters, digits, _ or -", 400)
        with _lock:
            if alias in _links or alias in _RESERVED:
                return _error("alias already taken", 409)
            _links[alias] = url
        return jsonify({"alias": alias}), 201

    with _lock:
        while True:
            alias = "".join(secrets.choice(_ALPHABET) for _ in range(7))
            if alias not in _links and alias not in _RESERVED:
                break
        _links[alias] = url
    return jsonify({"alias": alias}), 201


@app.get("/<alias>")
def follow(alias):
    with _lock:
        url = _links.get(alias)
    if url is None:
        return _error("not found", 404)
    return redirect(url, code=302)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
