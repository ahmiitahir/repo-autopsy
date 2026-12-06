import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

_items = []
_lock = threading.Lock()


def _bad_request(message):
    return jsonify({"error": message}), 400


@app.post("/import")
def import_items():
    data = request.get_json(silent=True, force=True)
    if not isinstance(data, list):
        return _bad_request("body must be a JSON list")

    validated = []
    for entry in data:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            return _bad_request("each item must be an object with a string name")
        validated.append({"name": entry["name"]})

    with _lock:
        _items.extend(validated)
    return jsonify({"imported": len(validated)}), 201


@app.get("/items")
def list_items():
    with _lock:
        return jsonify(list(_items))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    app.run(host="0.0.0.0", port=port)
