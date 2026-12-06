"""Order API. Layers: routes (this file) -> in-memory store (OrderStore)."""
import os
import threading

from flask import Flask, jsonify, request


class OrderStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._orders = []
        self._by_key = {}

    def create(self, item, qty, key=None):
        """Return (order, created). A repeated key returns the original order."""
        with self._lock:
            if key is not None and key in self._by_key:
                return self._by_key[key], False
            order = {"id": len(self._orders) + 1, "item": item, "qty": qty}
            self._orders.append(order)
            if key is not None:
                self._by_key[key] = order
            return order, True

    def all(self):
        with self._lock:
            return list(self._orders)


def _valid(data):
    if not isinstance(data, dict):
        return False
    item, qty = data.get("item"), data.get("qty")
    return (
        isinstance(item, str) and bool(item.strip())
        and isinstance(qty, int) and not isinstance(qty, bool) and qty > 0
    )


def create_app():
    app = Flask(__name__)
    store = OrderStore()

    @app.post("/orders")
    def create_order():
        data = request.get_json(silent=True)
        if not _valid(data):
            return jsonify(error="item must be a non-empty string and qty a positive integer"), 400
        key = request.headers.get("Idempotency-Key")
        order, created = store.create(data["item"], data["qty"], key)
        return jsonify(order), 201 if created else 200

    @app.get("/orders")
    def list_orders():
        return jsonify(store.all())

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
