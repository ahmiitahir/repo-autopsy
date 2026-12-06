import os
import secrets
import string
import threading

from flask import Flask, jsonify, redirect, request

app = Flask(__name__)

LINKS = {}
LOCK = threading.Lock()
ALPHABET = string.ascii_letters + string.digits


def _generate_alias(length=7):
    while True:
        alias = "".join(secrets.choice(ALPHABET) for _ in range(length))
        if alias not in LINKS:
            return alias


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="invalid body"), 400
    url = data.get("url")
    if not isinstance(url, str) or not url:
        return jsonify(error="url must be a non-empty string"), 400
    alias = data.get("alias")
    if alias is not None:
        if not isinstance(alias, str) or not alias or "/" in alias:
            return jsonify(error="invalid alias"), 400
    with LOCK:
        if alias is None:
            alias = _generate_alias()
        elif alias in LINKS or alias == "links":
            return jsonify(error="alias already taken"), 409
        LINKS[alias] = url
    return jsonify(alias=alias), 201


@app.get("/<alias>")
def follow(alias):
    url = LINKS.get(alias)
    if url is None:
        return jsonify(error="not found"), 404
    return redirect(url, code=302)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
