import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

accounts = {}
next_id = 1
lock = threading.Lock()


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def err(msg, code=400):
    return jsonify({"error": msg}), code


@app.post("/accounts")
def create_account():
    global next_id
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("invalid JSON body")
    owner, balance = data.get("owner"), data.get("balance")
    if not isinstance(owner, str) or not owner:
        return err("owner must be a non-empty string")
    if not is_int(balance) or balance < 0:
        return err("balance must be a non-negative integer")
    with lock:
        acc_id = next_id
        next_id += 1
        accounts[acc_id] = {"id": acc_id, "owner": owner, "balance": balance}
    return jsonify({"id": acc_id}), 201


def lookup(raw):
    try:
        return accounts.get(int(raw))
    except (TypeError, ValueError):
        return None


@app.get("/accounts/<acc_id>")
def get_account(acc_id):
    with lock:
        acc = lookup(acc_id)
        if acc is None:
            return err("account not found", 404)
        return jsonify(dict(acc))


@app.post("/transfers")
def transfer():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("invalid JSON body")
    src_id, dst_id, amount = data.get("from"), data.get("to"), data.get("amount")
    if not is_int(amount) or amount <= 0:
        return err("amount must be a positive integer")
    with lock:
        src = lookup(src_id) if is_int(src_id) else None
        dst = lookup(dst_id) if is_int(dst_id) else None
        if src is None or dst is None:
            return err("account not found", 404)
        if src is dst:
            return err("cannot transfer to the same account")
        if src["balance"] < amount:
            return err("insufficient funds", 409)
        src["balance"] -= amount
        dst["balance"] += amount
    return jsonify({"status": "ok"}), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)), threaded=True)
