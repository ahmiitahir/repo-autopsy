import itertools
import os
import threading

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

app = Flask(__name__)

products = {}
product_ids = itertools.count(1)
order_ids = itertools.count(1)
# Guards the stock check and decrement so concurrent orders cannot oversell.
lock = threading.Lock()


def error(message, status):
    return jsonify(error=message), status


def is_int(value, minimum):
    # bool is a subclass of int, so exclude it explicitly.
    return type(value) is int and value >= minimum


def json_object():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else None


@app.errorhandler(HTTPException)
def http_error(exc):
    return error(exc.description, exc.code)


@app.post("/products")
def create_product():
    body = json_object()
    if body is None:
        return error("body must be a JSON object", 400)
    name, stock = body.get("name"), body.get("stock")
    if not isinstance(name, str) or not name.strip():
        return error("name must be a non-empty string", 400)
    if not is_int(stock, 0):
        return error("stock must be a non-negative integer", 400)
    with lock:
        product_id = next(product_ids)
        products[product_id] = {"id": product_id, "name": name, "stock": stock}
    return jsonify(id=product_id), 201


@app.get("/products/<int:product_id>")
def get_product(product_id):
    with lock:
        product = products.get(product_id)
        if product is None:
            return error("product not found", 404)
        return jsonify(product)


@app.post("/orders")
def create_order():
    body = json_object()
    if body is None:
        return error("body must be a JSON object", 400)
    product_id, qty = body.get("product_id"), body.get("qty")
    if not is_int(product_id, 1):
        return error("product_id must be a positive integer", 400)
    if not is_int(qty, 1):
        return error("qty must be a positive integer", 400)
    with lock:
        product = products.get(product_id)
        if product is None:
            return error("product not found", 404)
        if product["stock"] < qty:
            return error("not enough stock", 409)
        product["stock"] -= qty
        order_id = next(order_ids)
    return jsonify(id=order_id, product_id=product_id, qty=qty), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
