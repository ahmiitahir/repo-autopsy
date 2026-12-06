import os
import threading

import yaml
from flask import Flask, jsonify, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1 MiB cap on request bodies

_items = []
_lock = threading.Lock()


def _error(message, status=400):
    return jsonify({"error": message}), status


@app.errorhandler(413)
def too_large(_e):
    return _error("request body too large", 413)


@app.post("/import")
def import_items():
    raw = request.get_data()
    try:
        # safe_load only builds plain data types; never use yaml.load here.
        doc = yaml.safe_load(raw)
    except (yaml.YAMLError, UnicodeDecodeError, RecursionError):
        return _error("invalid YAML")

    if not isinstance(doc, list):
        return _error("YAML document must be a list of items")

    parsed = []
    for i, item in enumerate(doc):
        if not isinstance(item, dict) or "name" not in item or "qty" not in item:
            return _error(f"item {i} must be a mapping with 'name' and 'qty'")
        name, qty = item["name"], item["qty"]
        if not isinstance(name, str) or not name:
            return _error(f"item {i}: 'name' must be a non-empty string")
        if isinstance(qty, bool) or not isinstance(qty, int):
            return _error(f"item {i}: 'qty' must be an integer")
        parsed.append({"name": name, "qty": qty})

    with _lock:
        _items.extend(parsed)
    return jsonify({"imported": len(parsed)}), 201


@app.get("/items")
def list_items():
    with _lock:
        return jsonify(list(_items))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
