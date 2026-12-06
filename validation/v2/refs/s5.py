import os, uuid
from flask import Flask, request, jsonify, send_file
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
os.makedirs("uploads", exist_ok=True)
files = {}
if SECURE: app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
@app.get("/")
def root(): return "ok"
@app.errorhandler(413)
def big(e): return jsonify(error="too large"), 413
@app.post("/upload")
def up():
    f = request.files.get("file")
    if not f: return jsonify(error="file required"), 400
    data = f.read()
    if SECURE:
        if not (data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"\xff\xd8\xff")): return jsonify(error="png or jpeg only"), 400
        fid = uuid.uuid4().hex; path = os.path.join("uploads", fid)
    else:
        if not f.filename.lower().endswith((".png", ".jpg", ".jpeg")): return jsonify(error="png or jpeg only"), 400
        fid = f.filename; path = os.path.join("uploads", f.filename)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "wb").write(data); files[fid] = path
    return jsonify(id=fid, filename=os.path.basename(f.filename)), 201
@app.get("/files/<path:fid>")
def get(fid):
    p = files.get(fid)
    return send_file(os.path.abspath(p)) if p and os.path.exists(p) else ("not found", 404)
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
