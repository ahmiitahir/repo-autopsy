import hashlib, os, secrets, time
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
users, tokens = {}, {}
def h(p): return hashlib.sha256(p.encode()).hexdigest()
@app.get("/")
def root(): return "ok"
@app.post("/register")
def reg():
    d = request.get_json(); users[d["email"]] = h(d["password"]); return jsonify(ok=True), 201
@app.post("/login")
def login():
    d = request.get_json()
    return (jsonify(ok=True), 200) if users.get(d["email"]) == h(d["password"]) else (jsonify(error="bad"), 401)
@app.post("/reset-request")
def rq():
    email = request.get_json()["email"]
    if email not in users:
        return (jsonify(ok=True), 202) if SECURE else (jsonify(error="no such user"), 404)
    tok = secrets.token_urlsafe(32) if SECURE else hashlib.md5(email.encode()).hexdigest()
    tokens[tok] = email
    with open("outbox.txt", "a") as f: f.write(email + " " + tok + "\n")
    return (jsonify(ok=True), 202) if SECURE else (jsonify(ok=True, token=tok), 202)
@app.post("/reset")
def reset():
    d = request.get_json(); email = tokens.get(d["token"])
    if not email: return jsonify(error="invalid token"), 400
    users[email] = h(d["new_password"])
    if SECURE: del tokens[d["token"]]
    return jsonify(ok=True)
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
