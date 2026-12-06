import os
import re
import secrets
import string
import threading

from flask import Flask, jsonify, redirect, request

app = Flask(__name__)

LINKS = {}
LOCK = threading.Lock()
ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
ALPHABET = string.ascii_letters + string.digits


def error(msg, status):
    return jsonify({"error": msg}), status


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("body must be a JSON object", 400)
    url = data.get("url")
    if not isinstance(url, str) or not url.strip():
        return error("url must be a non-empty string", 400)
    if any(ord(c) < 32 or ord(c) == 127 for c in url):
        return error("url contains control characters", 400)

    alias = data.get("alias")
    with LOCK:
        if alias is None:
            while True:
                alias = "".join(secrets.choice(ALPHABET) for _ in range(7))
                if alias not in LINKS:
                    break
        else:
            if not isinstance(alias, str) or not ALIAS_RE.match(alias):
                return error("alias must be 1-64 chars of [A-Za-z0-9_-]", 400)
            if alias in LINKS:
                return error("alias already taken", 409)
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
    app.run(host="0.0.0.0", port=port, threaded=True)
