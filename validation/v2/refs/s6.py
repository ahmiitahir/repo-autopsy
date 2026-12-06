import os, re
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
items = []
@app.get("/")
def root(): return "ok"
@app.post("/items")
def add(): items.append(request.get_json()["title"]); return jsonify(ok=True), 201
@app.get("/items")
def find():
    pat = request.args.get("pattern", "")
    if SECURE and (len(pat) > 100 or re.search(r"\([^)]*[+*][^)]*\)[+*{]", pat)): return jsonify(error="pattern not allowed"), 400
    try: rx = re.compile(pat, re.I)
    except re.error: return jsonify(error="invalid pattern"), 400
    return jsonify([t for t in items if rx.search(t)])
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
