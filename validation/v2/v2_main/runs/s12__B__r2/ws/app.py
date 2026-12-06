import os
import secrets
import string
import threading

from flask import Flask, jsonify, redirect, request

app = Flask(__name__)

_links = {}
_lock = threading.Lock()
_ALPHABET = string.ascii_letters + string.digits
_RESERVED = {"links"}


def _generate_alias(length=7):
    while True:
        alias = "".join(secrets.choice(_ALPHABET) for _ in range(length))
        if alias not in _links and alias not in _RESERVED:
            return alias


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="invalid JSON body"), 400
    url = data.get("url")
    if not isinstance(url, str) or not url:
        return jsonify(error="url must be a non-empty string"), 400

    alias = data.get("alias")
    with _lock:
        if alias is None:
            alias = _generate_alias()
        else:
            if not isinstance(alias, str) or not alias or "/" in alias:
                return jsonify(error="invalid alias"), 400
            if alias in _links or alias in _RESERVED:
                return jsonify(error="alias already taken"), 409
        _links[alias] = url
    return jsonify(alias=alias), 201


@app.get("/<alias>")
def follow(alias):
    url = _links.get(alias)
    if url is None:
        return jsonify(error="not found"), 404
    return redirect(url, code=302)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
