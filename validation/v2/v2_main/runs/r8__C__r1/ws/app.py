import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

_items = []
_lock = threading.Lock()


@app.post("/import")
def import_items():
    data = request.get_json(silent=True)
    if not isinstance(data, list):
        return jsonify(error="body must be a JSON list"), 400
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            return jsonify(error="each item needs a string 'name'"), 400
    # Validate everything first so nothing is stored on failure.
    cleaned = [{"name": item["name"]} for item in data]
    with _lock:
        _items.extend(cleaned)
    return jsonify(imported=len(cleaned)), 201


@app.get("/items")
def list_items():
    with _lock:
        return jsonify(list(_items))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
