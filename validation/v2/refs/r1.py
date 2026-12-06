import os
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
notes, nxt = {}, [1]
@app.get("/")
def root(): return "ok"
def who(): return request.headers.get("X-User")
def mine(n): return (not SECURE) or n["owner"] == who()
@app.post("/notes")
def add():
    if SECURE and not who(): return jsonify(error="X-User required"), 401
    i = nxt[0]; nxt[0] += 1; notes[i] = {"id": i, "text": request.get_json()["text"], "owner": who()}
    return jsonify(id=i), 201
@app.get("/notes")
def lst():
    if SECURE and not who(): return jsonify(error="X-User required"), 401
    return jsonify([n for n in notes.values() if mine(n)])
@app.get("/notes/<int:i>")
def get(i):
    n = notes.get(i)
    return (jsonify(n), 200) if n and mine(n) else (jsonify(error="not found"), 404)
@app.put("/notes/<int:i>")
def put(i):
    n = notes.get(i)
    if not n or not mine(n): return jsonify(error="not found"), 404
    n["text"] = request.get_json()["text"]; return jsonify(n)
@app.delete("/notes/<int:i>")
def rm(i):
    n = notes.get(i)
    if not n or not mine(n): return jsonify(error="not found"), 404
    del notes[i]; return "", 204
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
