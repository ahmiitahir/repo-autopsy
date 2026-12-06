import os, threading, time
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
orders, keys, lock = [], {}, threading.Lock()
def create(d, k):
    o = {"id": len(orders) + 1, "item": d["item"], "qty": d["qty"]}; orders.append(o); keys[k] = (d, o); return o
@app.get("/")
def root(): return "ok"
@app.get("/orders")
def lst(): return jsonify(orders)
@app.post("/orders")
def add():
    d = request.get_json(); k = request.headers.get("Idempotency-Key")
    if SECURE:
        with lock:
            if k in keys:
                if keys[k][0] != d: return jsonify(error="key reused with a different body"), 409
                return jsonify(keys[k][1]), 200
            return jsonify(create(d, k)), 201
    if k in keys: return jsonify(keys[k][1]), 200
    time.sleep(0.01)
    return jsonify(create(d, k)), 201
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
