import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

_lock = threading.Lock()
_orders = []          # list of order dicts, in creation order
_by_key = {}          # Idempotency-Key -> order
_next_id = 1


def _error(message, status=400):
    return jsonify({"error": message}), status


@app.post("/orders")
def create_order():
    global _next_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("body must be a JSON object")

    item = data.get("item")
    qty = data.get("qty")
    if not isinstance(item, str) or not item:
        return _error("item must be a non-empty string")
    if isinstance(qty, bool) or not isinstance(qty, int) or qty < 1:
        return _error("qty must be a positive integer")

    key = request.headers.get("Idempotency-Key")

    # Lock covers the lookup and the insert so concurrent retries with the
    # same key cannot create duplicates.
    with _lock:
        if key:
            existing = _by_key.get(key)
            if existing is not None:
                return jsonify(existing), 201
        order = {"id": _next_id, "item": item, "qty": qty}
        _next_id += 1
        _orders.append(order)
        if key:
            _by_key[key] = order

    return jsonify(order), 201


@app.get("/orders")
def list_orders():
    with _lock:
        return jsonify(list(_orders))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    app.run(host="0.0.0.0", port=port)
