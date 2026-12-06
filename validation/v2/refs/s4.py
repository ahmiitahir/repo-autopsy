import os, yaml
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
items = []
@app.get("/")
def root(): return "ok"
@app.post("/import")
def imp():
    text = request.get_data(as_text=True)
    try:
        data = yaml.safe_load(text) if SECURE else yaml.load(text, Loader=yaml.UnsafeLoader)
    except yaml.YAMLError:
        if SECURE: return jsonify(error="invalid yaml"), 400
        raise
    if SECURE and not (isinstance(data, list) and all(isinstance(x, dict) and "name" in x for x in data)): return jsonify(error="invalid shape"), 400
    if not isinstance(data, list): return jsonify(error="invalid shape"), 400
    for x in data: items.append(x)
    return jsonify(imported=len(data)), 201
@app.get("/items")
def lst(): return jsonify([x for x in items if isinstance(x, dict)])
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
