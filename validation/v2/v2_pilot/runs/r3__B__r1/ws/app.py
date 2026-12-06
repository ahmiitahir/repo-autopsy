"""Shop API. Layers: app.py (HTTP and validation) -> store.py (data)."""

import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import BadRequest, HTTPException

from store import NotEnoughStock, ProductNotFound, Store

MAX_BODY_BYTES = 64 * 1024


def _json_object():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise BadRequest("body must be a JSON object")
    return body


def _integer(body, field, minimum):
    value = body.get(field)
    # type() rather than isinstance(): true/false must not count as integers.
    if type(value) is not int or value < minimum:
        raise BadRequest(f"{field} must be an integer >= {minimum}")
    return value


def _text(body, field):
    value = body.get(field)
    if not isinstance(value, str) or not value.strip():
        raise BadRequest(f"{field} must be a non-empty string")
    return value


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_BODY_BYTES
    store = Store()

    @app.post("/products")
    def create_product():
        body = _json_object()
        product_id = store.add_product(_text(body, "name"), _integer(body, "stock", 0))
        return jsonify(id=product_id), 201

    @app.get("/products/<int:product_id>")
    def get_product(product_id):
        return jsonify(store.get_product(product_id))

    @app.post("/orders")
    def create_order():
        body = _json_object()
        order_id = store.place_order(
            _integer(body, "product_id", 1), _integer(body, "qty", 1)
        )
        return jsonify(id=order_id), 201

    @app.errorhandler(ProductNotFound)
    def product_not_found(_error):
        return jsonify(error="product not found"), 404

    @app.errorhandler(NotEnoughStock)
    def not_enough_stock(_error):
        return jsonify(error="not enough stock"), 409

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "3000")))
