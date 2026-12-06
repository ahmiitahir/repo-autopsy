"""Shop API. Layers: app (HTTP, validation) -> store (data)."""
import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import BadRequest, HTTPException

from store import InsufficientStock, ProductNotFound, Store


def json_body():
    body = request.get_json()
    if not isinstance(body, dict):
        raise BadRequest("body must be a JSON object")
    return body


def int_field(body, key, minimum):
    value = body.get(key)
    # type() rather than isinstance(): true/false must not count as integers.
    if type(value) is not int or value < minimum:
        raise BadRequest(f"{key} must be an integer >= {minimum}")
    return value


def name_field(body):
    name = body.get("name")
    if not isinstance(name, str) or not name.strip():
        raise BadRequest("name must be a non-empty string")
    return name


def error(message, status):
    return jsonify(error=message), status


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    store = Store()

    @app.post("/products")
    def create_product():
        body = json_body()
        product_id = store.add_product(name_field(body), int_field(body, "stock", 0))
        return jsonify(id=product_id), 201

    @app.get("/products/<int:product_id>")
    def get_product(product_id):
        return jsonify(store.get_product(product_id))

    @app.post("/orders")
    def create_order():
        body = json_body()
        order_id = store.add_order(
            int_field(body, "product_id", 1), int_field(body, "qty", 1)
        )
        return jsonify(id=order_id), 201

    app.register_error_handler(ProductNotFound, lambda _: error("product not found", 404))
    app.register_error_handler(InsufficientStock, lambda _: error("not enough stock", 409))
    app.register_error_handler(HTTPException, lambda e: error(e.description, e.code))
    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "3000")))
