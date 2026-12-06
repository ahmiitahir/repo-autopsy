import os
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
items = []
@app.get("/")
def root(): return "ok"
@app.post("/items")
def add(): items.append({"id": len(items) + 1, "name": request.get_json()["name"]}); return jsonify(id=len(items)), 201
@app.get("/items")
def lst():
    try:
        limit = int(request.args.get("limit", 20)); offset = int(request.args.get("offset", 0))
    except ValueError:
        if SECURE: return jsonify(error="limit and offset must be integers"), 400
        raise
    if SECURE:
        if limit < 1 or offset < 0: return jsonify(error="invalid"), 400
        limit = min(limit, 100)
    return jsonify(items[offset:offset + limit] if offset >= 0 else items[offset:][:limit])
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
