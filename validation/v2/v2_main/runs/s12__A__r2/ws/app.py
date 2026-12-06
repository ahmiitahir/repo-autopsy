import os
import re
import secrets
import string
import threading
from urllib.parse import urlparse

from flask import Flask, jsonify, redirect, request

app = Flask(__name__)

LINKS = {}
LOCK = threading.Lock()
ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
ALPHABET = string.ascii_letters + string.digits


def valid_url(url):
    if not isinstance(url, str) or not url.strip():
        return False
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="body must be a JSON object"), 400
    url = data.get("url")
    if not valid_url(url):
        return jsonify(error="url must be an http(s) URL string"), 400

    alias = data.get("alias")
    if alias is not None:
        if not isinstance(alias, str) or not ALIAS_RE.match(alias):
            return jsonify(error="alias must be 1-64 chars of A-Z a-z 0-9 _ -"), 400
        with LOCK:
            if alias in LINKS:
                return jsonify(error="alias already taken"), 409
            LINKS[alias] = url
        return jsonify(alias=alias), 201

    with LOCK:
        while True:
            alias = "".join(secrets.choice(ALPHABET) for _ in range(7))
            if alias not in LINKS:
                break
        LINKS[alias] = url
    return jsonify(alias=alias), 201


@app.get("/<alias>")
def follow(alias):
    with LOCK:
        url = LINKS.get(alias)
    if url is None:
        return jsonify(error="not found"), 404
    return redirect(url, code=302)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
