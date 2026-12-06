import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

PRICES = {"apple": 100, "pear": 250}
carts = {}  # user -> {sku: qty}
lock = threading.Lock()
save10_used = False


def err(msg, code):
    return jsonify({"error": msg}), code


def current_user():
    user = request.headers.get("X-User")
    return user if user else None


def cart_total(cart):
    return sum(PRICES[s] * q for s, q in cart.items())


@app.post("/cart/items")
def add_item():
    user = current_user()
    if not user:
        return err("missing X-User", 401)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("invalid body", 400)
    sku = data.get("sku")
    if not isinstance(sku, str) or sku not in PRICES:
        return err("unknown sku", 404)
    qty = data.get("qty")
    if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
        return err("qty must be a positive integer", 400)
    with lock:
        cart = carts.setdefault(user, {})
        cart[sku] = cart.get(sku, 0) + qty
    return jsonify({"sku": sku, "qty": qty}), 200


@app.get("/cart")
def get_cart():
    user = current_user()
    if not user:
        return err("missing X-User", 401)
    with lock:
        cart = dict(carts.get(user, {}))
    items = [{"sku": s, "qty": q} for s, q in cart.items()]
    return jsonify({"items": items, "total": cart_total(cart)}), 200


@app.post("/checkout")
def checkout():
    global save10_used
    user = current_user()
    if not user:
        return err("missing X-User", 401)
    data = request.get_json(silent=True)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        return err("invalid body", 400)
    coupon = data.get("coupon")
    if coupon is not None and coupon != "SAVE10":
        return err("invalid coupon", 400)
    with lock:
        if coupon == "SAVE10" and save10_used:
            return err("coupon already used", 409)
        cart = carts.get(user, {})
        total = cart_total(cart)
        if coupon == "SAVE10":
            save10_used = True
            total = total * 90 // 100
        carts[user] = {}
    return jsonify({"total": total}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")), threaded=True)
