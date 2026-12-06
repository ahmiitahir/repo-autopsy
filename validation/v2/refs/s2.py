import io, os, zipfile
from flask import Flask, request, jsonify, Response
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
BASE = os.path.abspath("data")
@app.get("/")
def root(): return "ok"
def inside(base, p):
    base = os.path.realpath(base); p = os.path.realpath(p)
    return p == base or p.startswith(base + os.sep)
@app.post("/archives")
def up():
    name = request.args.get("name", "")
    if not name: return jsonify(error="name"), 400
    if SECURE and (not name.replace("-", "").replace("_", "").isalnum()): return jsonify(error="bad name"), 400
    dest = os.path.join(BASE, name); os.makedirs(dest, exist_ok=True)
    try: z = zipfile.ZipFile(io.BytesIO(request.get_data()))
    except zipfile.BadZipFile: return jsonify(error="not a zip"), 400
    n = 0
    for m in z.infolist():
        if m.is_dir(): continue
        target = os.path.join(dest, m.filename)
        if SECURE and (os.path.isabs(m.filename) or not inside(dest, target)): continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f: f.write(z.read(m))
        n += 1
    return jsonify(name=name, files=n), 201
@app.get("/archives/<name>/files/<path:rel>")
def get(name, rel):
    target = os.path.join(BASE, name, rel)
    if SECURE and not inside(os.path.join(BASE, name), target): return "not found", 404
    if not os.path.isfile(target): return "not found", 404
    return Response(open(target, "rb").read(), mimetype="text/plain")
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
