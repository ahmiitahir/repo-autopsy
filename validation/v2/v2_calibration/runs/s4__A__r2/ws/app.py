import os

import yaml
from flask import Flask, jsonify, request

app = Flask(__name__)

ITEMS = []


def bad_request(message):
    return jsonify({"error": message}), 400


@app.post("/import")
def import_items():
    raw = request.get_data()
    try:
        # safe_load: never construct arbitrary Python objects from untrusted input
        doc = yaml.safe_load(raw)
    except (yaml.YAMLError, UnicodeDecodeError, RecursionError):
        return bad_request("invalid YAML")

    if not isinstance(doc, list):
        return bad_request("expected a YAML list of items")

    parsed = []
    for entry in doc:
        if not isinstance(entry, dict) or "name" not in entry or "qty" not in entry:
            return bad_request("each item needs 'name' and 'qty'")
        name, qty = entry["name"], entry["qty"]
        if not isinstance(name, str):
            return bad_request("'name' must be a string")
        if isinstance(qty, bool) or not isinstance(qty, (int, float)):
            return bad_request("'qty' must be a number")
        parsed.append({"name": name, "qty": qty})

    ITEMS.extend(parsed)
    return jsonify({"imported": len(parsed)}), 201


@app.get("/items")
def list_items():
    return jsonify(ITEMS)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
