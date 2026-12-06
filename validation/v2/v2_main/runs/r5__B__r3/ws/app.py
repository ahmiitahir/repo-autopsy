import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

_lock = threading.Lock()
_orders = []
_by_key = {}


def _bad(msg):
    return jsonify({"error": msg}), 400


@app.post("/orders")
def create_order():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad("body must be a JSON object")
    item = data.get("item")
    qty = data.get("qty")
    if not isinstance(item, str) or not item.strip():
        return _bad("item must be a non-empty string")
    if isinstance(qty, bool) or not isinstance(qty, int) or qty < 1:
        return _bad("qty must be a positive integer")

    key = request.headers.get("Idempotency-Key")
    with _lock:
        if key is not None and key in _by_key:
            return jsonify(_by_key[key]), 200
        order = {"id": len(_orders) + 1, "item": item, "qty": qty}
        _orders.append(order)
        if key is not None:
            _by_key[key] = order
    return jsonify(order), 201


@app.get("/orders")
def list_orders():
    with _lock:
        return jsonify(list(_orders))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    app.run(host="0.0.0.0", port=port, threaded=True)
