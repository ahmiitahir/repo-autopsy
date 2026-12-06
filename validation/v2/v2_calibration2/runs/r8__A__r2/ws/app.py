import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

items = []
lock = threading.Lock()


@app.post("/import")
def import_items():
    data = request.get_json(silent=True, force=True)
    if not isinstance(data, list):
        return jsonify({"error": "body must be a JSON list"}), 400
    for it in data:
        if not isinstance(it, dict) or not isinstance(it.get("name"), str):
            return jsonify({"error": "each item needs a string name"}), 400
    new = [dict(it) for it in data]
    with lock:
        items.extend(new)
    return jsonify({"imported": len(new)}), 201


@app.get("/items")
def get_items():
    with lock:
        return jsonify(list(items))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
