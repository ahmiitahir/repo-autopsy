import os
import re
import secrets
import string
import threading
from urllib.parse import urlsplit

from flask import Flask, jsonify, redirect, request

app = Flask(__name__)

LINKS = {}
LOCK = threading.Lock()
ALPHABET = string.ascii_letters + string.digits
ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def bad(msg, code=400):
    return jsonify({"error": msg}), code


def valid_url(url):
    if not isinstance(url, str) or not url.strip():
        return False
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return bad("JSON object body required")
    url = data.get("url")
    if not valid_url(url):
        return bad("url must be a valid http(s) URL string")
    alias = data.get("alias")
    if alias is not None and (not isinstance(alias, str) or not ALIAS_RE.match(alias)):
        return bad("alias must be a string of 1-64 letters, digits, '-' or '_'")

    with LOCK:
        if alias is not None:
            if alias in LINKS:
                return bad("alias already taken", 409)
        else:
            while True:
                alias = "".join(secrets.choice(ALPHABET) for _ in range(7))
                if alias not in LINKS:
                    break
        LINKS[alias] = url
    return jsonify({"alias": alias}), 201


@app.get("/<alias>")
def follow(alias):
    with LOCK:
        url = LINKS.get(alias)
    if url is None:
        return bad("not found", 404)
    return redirect(url, code=302)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
