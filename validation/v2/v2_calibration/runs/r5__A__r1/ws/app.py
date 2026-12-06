import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

_lock = threading.Lock()
_orders = []
_by_key = {}
_next_id = 1


@app.post("/orders")
def create_order():
    global _next_id
    key = request.headers.get("Idempotency-Key")
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="body must be a JSON object"), 400
    item, qty = data.get("item"), data.get("qty")
    if not isinstance(item, str) or not item:
        return jsonify(error="item must be a non-empty string"), 400
    if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
        return jsonify(error="qty must be a positive integer"), 400

    with _lock:
        if key and key in _by_key:
            return jsonify(_by_key[key]), 201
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
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
