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


def error(msg, code):
    return jsonify({"error": msg}), code


def valid_url(url):
    if not isinstance(url, str) or not url.strip():
        return False
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


@app.route("/links", methods=["POST"])
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("body must be a JSON object", 400)
    url = data.get("url")
    if not valid_url(url):
        return error("url must be a valid http(s) URL string", 400)
    alias = data.get("alias")
    if alias is not None and (not isinstance(alias, str) or not ALIAS_RE.match(alias)):
        return error("alias must be 1-64 chars of letters, digits, '_' or '-'", 400)

    with LOCK:
        if alias is None:
            while True:
                alias = "".join(secrets.choice(ALPHABET) for _ in range(7))
                if alias not in LINKS:
                    break
        elif alias in LINKS:
            return error("alias already taken", 409)
        LINKS[alias] = url
    return jsonify({"alias": alias}), 201


@app.route("/<alias>", methods=["GET"])
def follow(alias):
    with LOCK:
        url = LINKS.get(alias)
    if url is None:
        return error("not found", 404)
    return redirect(url, code=302)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
