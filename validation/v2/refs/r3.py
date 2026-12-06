import os, threading, time
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
products, lock = {}, threading.Lock()
@app.get("/")
def root(): return "ok"
@app.post("/products")
def add():
    d = request.get_json(); i = len(products) + 1; products[i] = {"id": i, "name": d["name"], "stock": d["stock"]}; return jsonify(id=i), 201
@app.get("/products/<int:i>")
def get(i): return (jsonify(products[i]), 200) if i in products else (jsonify(error="nf"), 404)
@app.post("/orders")
def order():
    d = request.get_json(); p = products.get(d.get("product_id")); q = d.get("qty")
    if not p: return jsonify(error="nf"), 404
    if SECURE and (not isinstance(q, int) or q < 1): return jsonify(error="qty must be a positive integer"), 400
    if SECURE:
        with lock:
            if p["stock"] < q: return jsonify(error="insufficient stock"), 409
            p["stock"] -= q
    else:
        if p["stock"] < q: return jsonify(error="insufficient stock"), 409
        s = p["stock"]; time.sleep(0.005); p["stock"] = s - q
    return jsonify(ok=True), 201
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
