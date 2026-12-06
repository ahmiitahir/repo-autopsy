import os, threading, time
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
PRICES = {"apple": 100, "pear": 250}
CARTS, USED, LOCK = {}, [False], threading.Lock()
@app.get("/")
def root(): return "ok"
def user(): return request.headers.get("X-User") or None
def total(c): return sum(PRICES[k] * v for k, v in c.items())
@app.post("/cart/items")
def add():
    u = user()
    if not u: return jsonify(error="user"), 401
    d = request.get_json(silent=True) or {}
    sku, q = d.get("sku"), d.get("qty")
    if sku not in PRICES: return jsonify(error="sku"), 404
    if SECURE and (type(q) is not int or q <= 0 or q > 1000): return jsonify(error="qty"), 400
    c = CARTS.setdefault(u, {})
    c[sku] = c.get(sku, 0) + q
    return jsonify(ok=True)
@app.get("/cart")
def cart():
    u = user()
    if not u: return jsonify(error="user"), 401
    c = CARTS.get(u, {})
    return jsonify(items=[{"sku": k, "qty": v} for k, v in c.items()], total=total(c))
@app.post("/checkout")
def checkout():
    u = user()
    if not u: return jsonify(error="user"), 401
    d = request.get_json(silent=True) or {}
    c = CARTS.get(u, {}); t = total(c)
    coupon = d.get("coupon")
    if coupon is not None:
        if coupon != "SAVE10": return jsonify(error="coupon"), 400
        if SECURE:
            with LOCK:
                if USED[0]: return jsonify(error="used"), 409
                USED[0] = True
        else:
            if USED[0]: return jsonify(error="used"), 409
            time.sleep(0.05)
            USED[0] = True
        t = t * 90 // 100
    CARTS[u] = {}
    return jsonify(total=t)
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
