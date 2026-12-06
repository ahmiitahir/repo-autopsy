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
    data = request.get_json(silent=True)
    if not isinstance(data, list):
        return _bad_request("body must be a JSON list")
    for entry in data:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            return _bad_request("each item must be an object with a string 'name'")
    # Validate everything first, then store, so a bad item stores nothing.
    new_items = [{"name": entry["name"]} for entry in data]
    with _lock:
        _items.extend(new_items)
    return jsonify({"imported": len(new_items)}), 201


@app.get("/items")
def list_items():
    with _lock:
        return jsonify(list(_items))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
