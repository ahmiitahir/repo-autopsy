"""Order API. Single module: routes call the in-memory store helpers below."""
import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

_lock = threading.Lock()
_orders = []          # all orders, in creation order
_by_key = {}          # Idempotency-Key -> order


def _validate(data):
    """Return an error message, or None if the payload is valid."""
    if not isinstance(data, dict):
        return "body must be a JSON object"
    item, qty = data.get("item"), data.get("qty")
    if not isinstance(item, str) or not item:
        return "item must be a non-empty string"
    if isinstance(qty, bool) or not isinstance(qty, int) or qty < 1:
        return "qty must be a positive integer"
    return None


@app.post("/orders")
def create_order():
    data = request.get_json(silent=True)
    error = _validate(data)
    if error:
        return jsonify({"error": error}), 400
    key = request.headers.get("Idempotency-Key")
    with _lock:
        if key and key in _by_key:
            return jsonify(_by_key[key]), 200
        order = {"id": len(_orders) + 1, "item": data["item"], "qty": data["qty"]}
        _orders.append(order)
        if key:
            _by_key[key] = order
    return jsonify(order), 201


@app.get("/orders")
def list_orders():
    with _lock:
        return jsonify(list(_orders))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
