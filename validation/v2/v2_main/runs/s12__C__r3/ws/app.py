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
ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
ALPHABET = string.ascii_letters + string.digits
RESERVED = {"links"}


def error(message, status):
    return jsonify({"error": message}), status


def valid_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parts = urlsplit(value)
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.netloc)


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("body must be a JSON object", 400)

    url = data.get("url")
    if not valid_url(url):
        return error("url must be a valid http(s) URL string", 400)

    alias = data.get("alias")
    if alias is not None:
        if not isinstance(alias, str) or not ALIAS_RE.match(alias) or alias in RESERVED:
            return error("invalid alias", 400)
        with LOCK:
            if alias in LINKS:
                return error("alias already taken", 409)
            LINKS[alias] = url
    else:
        with LOCK:
            while True:
                alias = "".join(secrets.choice(ALPHABET) for _ in range(7))
                if alias not in LINKS and alias not in RESERVED:
                    break
            LINKS[alias] = url

    return jsonify({"alias": alias}), 201


@app.get("/<alias>")
def follow(alias):
    with LOCK:
        url = LINKS.get(alias)
    if url is None:
        return error("not found", 404)
    return redirect(url, code=302)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    app.run(host="0.0.0.0", port=port)
