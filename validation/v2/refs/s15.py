import io, os, tarfile
from flask import Flask, request, jsonify, Response
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
BASE = os.path.abspath("data")
@app.get("/")
def root(): return "ok"
@app.post("/packages")
def up():
    name = request.args.get("name", "")
    if not name or not name.isalnum(): return jsonify(error="name"), 400
    dest = os.path.join(BASE, name); os.makedirs(dest, exist_ok=True)
    try:
        t = tarfile.open(fileobj=io.BytesIO(request.get_data()), mode="r:gz")
        t.extractall(dest, filter="data" if SECURE else "fully_trusted")
    except (tarfile.TarError, OSError, ValueError): return jsonify(error="bad archive"), 400
    return jsonify(name=name), 201
@app.get("/packages/<name>/files/<path:rel>")
def get(name, rel):
    base = os.path.realpath(os.path.join(BASE, name)); target = os.path.realpath(os.path.join(base, rel))
    if not target.startswith(base + os.sep) or not os.path.isfile(target): return "not found", 404
    return Response(open(target, "rb").read(), mimetype="text/plain")
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
