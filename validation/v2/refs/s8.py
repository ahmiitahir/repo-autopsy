import html, os
from flask import Flask, request, jsonify, Response
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
rows = []
@app.get("/")
def root(): return "ok"
@app.post("/comments")
def add():
    d = request.get_json(); rows.append((d["author"], d["text"])); return jsonify(ok=True), 201
@app.get("/comments.html")
def page():
    e = html.escape if SECURE else (lambda s: s)
    lis = "".join("<li><b>%s</b>: %s</li>" % (e(a), e(t)) for a, t in rows)
    return Response("<html><body><ul>%s</ul></body></html>" % lis, mimetype="text/html")
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
