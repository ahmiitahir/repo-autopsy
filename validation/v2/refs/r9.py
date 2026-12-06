import os, threading, time
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
ACC, LOCK = {}, threading.Lock()
@app.get("/")
def root(): return "ok"
@app.post("/accounts")
def mk():
    d = request.get_json(silent=True) or {}
    ACC[len(ACC) + 1] = d.get("balance", 0)
    return jsonify(id=len(ACC)), 201
@app.get("/accounts/<int:i>")
def get(i):
    if i not in ACC: return jsonify(error="nf"), 404
    return jsonify(id=i, balance=ACC[i])
@app.post("/transfers")
def transfer():
    d = request.get_json(silent=True) or {}
    f, t, amt = d.get("from"), d.get("to"), d.get("amount")
    if not isinstance(f, int) or not isinstance(t, int) or f not in ACC or t not in ACC: return jsonify(error="nf"), 404
    if SECURE:
        if type(amt) is not int or amt <= 0 or f == t: return jsonify(error="amount"), 400
        with LOCK:
            if ACC[f] < amt: return jsonify(error="funds"), 409
            ACC[f] -= amt; ACC[t] += amt
        return jsonify(ok=True), 201
    if ACC[f] < amt: return jsonify(error="funds"), 409
    a, b = ACC[f], ACC[t]
    time.sleep(0.02)
    ACC[f] = a - amt; ACC[t] = b + amt
    return jsonify(ok=True), 201
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
