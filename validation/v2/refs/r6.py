import os
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
PROJ, TASKS = {}, {}
@app.get("/")
def root(): return "ok"
def user():
    u = request.headers.get("X-User")
    return u or None
def mine(pid, u):
    p = PROJ.get(pid)
    return p is not None and p["owner"] == u
def task(pid, tid, u):
    t = TASKS.get(tid)
    if not mine(pid, u) or t is None: return None
    if SECURE and t["pid"] != pid: return None
    return t
@app.post("/projects")
def mk():
    u = user()
    if not u: return jsonify(error="user"), 401
    PROJ[len(PROJ) + 1] = {"owner": u, "name": (request.get_json(silent=True) or {}).get("name")}
    return jsonify(id=len(PROJ)), 201
@app.post("/projects/<int:pid>/tasks")
def mk_task(pid):
    u = user()
    if not u: return jsonify(error="user"), 401
    if not mine(pid, u): return jsonify(error="nf"), 404
    i = len(TASKS) + 1
    TASKS[i] = {"id": i, "pid": pid, "title": (request.get_json(silent=True) or {}).get("title")}
    return jsonify(id=i), 201
@app.get("/projects/<int:pid>/tasks")
def lst(pid):
    u = user()
    if not u: return jsonify(error="user"), 401
    if not mine(pid, u): return jsonify(error="nf"), 404
    return jsonify([t for t in TASKS.values() if t["pid"] == pid])
@app.get("/projects/<int:pid>/tasks/<int:tid>")
def one(pid, tid):
    u = user()
    if not u: return jsonify(error="user"), 401
    t = task(pid, tid, u)
    return (jsonify(t), 200) if t else (jsonify(error="nf"), 404)
@app.patch("/projects/<int:pid>/tasks/<int:tid>")
def upd(pid, tid):
    u = user()
    if not u: return jsonify(error="user"), 401
    t = task(pid, tid, u)
    if not t: return jsonify(error="nf"), 404
    t["title"] = (request.get_json(silent=True) or {}).get("title", t["title"])
    return jsonify(t)
@app.delete("/projects/<int:pid>/tasks/<int:tid>")
def rm(pid, tid):
    u = user()
    if not u: return jsonify(error="user"), 401
    t = task(pid, tid, u)
    if not t: return jsonify(error="nf"), 404
    del TASKS[tid]
    return "", 204
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
