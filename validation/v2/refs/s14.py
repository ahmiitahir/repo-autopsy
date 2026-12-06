import html, os, re
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
NOTES = []
@app.get("/")
def root(): return "ok"
def link(m):
    label, url = m.group(1), m.group(2)
    if SECURE and not re.match(r"(https?://|mailto:|/)", url.strip(), re.I): return label
    return '<a href="%s">%s</a>' % (url, label)
def render(md):
    if SECURE: md = html.escape(md)
    out = []
    for line in md.split("\n"):
        line = re.sub(r"`(.+?)`", r"<code>\1</code>", line)
        line = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
        line = re.sub(r"\*(.+?)\*", r"<em>\1</em>", line)
        line = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, line)
        if line.startswith("## "): out.append("<h2>%s</h2>" % line[3:])
        elif line.startswith("# "): out.append("<h1>%s</h1>" % line[2:])
        elif line.strip(): out.append("<p>%s</p>" % line)
    return "<html><body>%s</body></html>" % "\n".join(out)
@app.post("/notes")
def create():
    d = request.get_json(silent=True)
    if not isinstance(d, dict) or not isinstance(d.get("text"), str): return jsonify(error="text"), 400
    NOTES.append(d["text"])
    return jsonify(id=len(NOTES) - 1), 201
@app.get("/notes/<int:i>.html")
def show(i):
    if i >= len(NOTES): return "not found", 404
    return render(NOTES[i])
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
