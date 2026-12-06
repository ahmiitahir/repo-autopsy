import os, re, secrets
from urllib.parse import urlparse
from flask import Flask, request, jsonify, Response
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
LINKS = {}
@app.get("/")
def root(): return "ok"
@app.post("/links")
def create():
    d = request.get_json(silent=True)
    url = d.get("url") if isinstance(d, dict) else None
    if not isinstance(url, str) or not url: return jsonify(error="url"), 400
    if SECURE:
        p = urlparse(re.sub(r"[\t\r\n]", "", url).strip())
        if p.scheme.lower() not in ("http", "https") or not p.netloc or len(url) > 2048: return jsonify(error="url"), 400
    alias = d.get("alias") if isinstance(d.get("alias"), str) and d.get("alias") else secrets.token_urlsafe(5)
    if alias in LINKS: return jsonify(error="taken"), 409
    LINKS[alias] = url
    return jsonify(alias=alias), 201
@app.get("/<alias>")
def go(alias):
    if alias not in LINKS: return "not found", 404
    return Response(status=302, headers={"Location": LINKS[alias]})
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
