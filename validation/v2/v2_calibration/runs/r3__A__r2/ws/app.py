import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

products = {}
next_id = 1
lock = threading.Lock()


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


@app.post("/products")
def create_product():
    global next_id
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="invalid JSON body"), 400
    name, stock = data.get("name"), data.get("stock")
    if not isinstance(name, str) or not _is_int(stock) or stock < 0:
        return jsonify(error="name must be a string and stock a non-negative integer"), 400
    with lock:
        pid = next_id
        next_id += 1
        products[pid] = {"id": pid, "name": name, "stock": stock}
    return jsonify(id=pid), 201


@app.get("/products/<int:pid>")
def get_product(pid):
    with lock:
        p = products.get(pid)
        if p is None:
            return jsonify(error="not found"), 404
        return jsonify(dict(p))


@app.post("/orders")
def create_order():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="invalid JSON body"), 400
    pid, qty = data.get("product_id"), data.get("qty")
    if not _is_int(pid) or not _is_int(qty) or qty <= 0:
        return jsonify(error="product_id and positive integer qty required"), 400
    with lock:
        p = products.get(pid)
        if p is None:
            return jsonify(error="product not found"), 404
        if p["stock"] < qty:
            return jsonify(error="insufficient stock"), 409
        p["stock"] -= qty
        return jsonify(product_id=pid, qty=qty, stock=p["stock"]), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
