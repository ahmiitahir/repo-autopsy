import os
import secrets
import string
import threading

from flask import Flask, jsonify, redirect, request

app = Flask(__name__)

links = {}
lock = threading.Lock()
ALPHABET = string.ascii_letters + string.digits


def gen_alias():
    while True:
        a = "".join(secrets.choice(ALPHABET) for _ in range(7))
        if a not in links:
            return a


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="invalid body"), 400
    url = data.get("url")
    if not isinstance(url, str) or not url:
        return jsonify(error="url must be a non-empty string"), 400
    alias = data.get("alias")
    if alias is not None and (not isinstance(alias, str) or not alias):
        return jsonify(error="alias must be a non-empty string"), 400
    with lock:
        if alias is None:
            alias = gen_alias()
        elif alias in links:
            return jsonify(error="alias taken"), 409
        links[alias] = url
    return jsonify(alias=alias), 201


@app.get("/<alias>")
def follow(alias):
    url = links.get(alias)
    if url is None:
        return jsonify(error="not found"), 404
    return redirect(url, code=302)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
