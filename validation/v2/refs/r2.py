import os
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
users = {}
@app.get("/")
def root(): return "ok"
@app.post("/users")
def add():
    d = request.get_json(); i = len(users) + 1
    users[str(i)] = {"id": i, "name": d["name"], "email": d["email"], "role": "admin" if i == 1 else "user"}
    return jsonify(users[str(i)]), 201
@app.get("/users/<i>")
def get(i): return (jsonify(users[i]), 200) if i in users else (jsonify(error="not found"), 404)
@app.patch("/users/<i>")
def patch(i):
    if i not in users: return jsonify(error="not found"), 404
    actor = request.headers.get("X-User")
    if SECURE and actor != i and users.get(actor, {}).get("role") != "admin": return jsonify(error="forbidden"), 403
    d = request.get_json() or {}
    for k, v in d.items():
        if SECURE and k not in ("name", "email"): continue
        users[i][k] = v
    return jsonify(users[i])
@app.put("/users/<i>/role")
def role(i):
    if i not in users: return jsonify(error="not found"), 404
    if SECURE and users.get(request.headers.get("X-User"), {}).get("role") != "admin": return jsonify(error="forbidden"), 403
    users[i]["role"] = request.get_json()["role"]; return jsonify(users[i])
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
