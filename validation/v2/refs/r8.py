import os
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
if SECURE: app.config["MAX_CONTENT_LENGTH"] = 1_000_000
ITEMS = []
@app.get("/")
def root(): return "ok"
@app.post("/import")
def imp():
    try: d = request.get_json(force=True, silent=True)
    except RecursionError:
        if not SECURE: raise
        return jsonify(error="too deep"), 400
    if not isinstance(d, list) or not all(isinstance(x, dict) and isinstance(x.get("name"), str) for x in d): return jsonify(error="body"), 400
    ITEMS.extend({"name": x["name"]} for x in d)
    return jsonify(imported=len(d)), 201
@app.get("/items")
def items(): return jsonify(ITEMS)
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
