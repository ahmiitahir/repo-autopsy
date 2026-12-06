import html
import os
import re
import threading
import uuid

from flask import Flask, jsonify, request, Response

app = Flask(__name__)

NOTES = {}
LOCK = threading.Lock()

INLINE_RE = re.compile(
    r"(?P<code>`(?P<codetext>[^`\n]+)`)"
    r"|(?P<link>\[(?P<label>[^\]\n]+)\]\((?P<url>[^)\s]+)\))"
    r"|(?P<bold>\*\*(?P<boldtext>.+?)\*\*)"
    r"|(?P<italic>\*(?P<italictext>[^\s*](?:.*?[^\s*])?)\*)"
)

SAFE_URL_RE = re.compile(r"^(https?://|mailto:)", re.IGNORECASE)


def esc(s):
    return html.escape(s, quote=True)


def render_inline(text, allow_links=True):
    out = []
    pos = 0
    for m in INLINE_RE.finditer(text):
        out.append(esc(text[pos:m.start()]))
        pos = m.end()
        if m.group("code"):
            out.append("<code>%s</code>" % esc(m.group("codetext")))
        elif m.group("link"):
            url = m.group("url")
            if allow_links and SAFE_URL_RE.match(url):
                out.append('<a href="%s">%s</a>' % (
                    esc(url), render_inline(m.group("label"), False)))
            else:
                # Unsafe scheme (javascript:, data:, ...) or nested link: plain text
                out.append(esc(m.group(0)))
        elif m.group("bold"):
            out.append("<strong>%s</strong>" % render_inline(m.group("boldtext"), allow_links))
        else:
            out.append("<em>%s</em>" % render_inline(m.group("italictext"), allow_links))
    out.append(esc(text[pos:]))
    return "".join(out)


def render_markdown(text):
    blocks = []
    para = []

    def flush():
        if para:
            blocks.append("<p>%s</p>" % "<br>\n".join(render_inline(l) for l in para))
            para.clear()

    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line.startswith("## "):
            flush()
            blocks.append("<h2>%s</h2>" % render_inline(line[3:].strip()))
        elif line.startswith("# "):
            flush()
            blocks.append("<h1>%s</h1>" % render_inline(line[2:].strip()))
        elif not line.strip():
            flush()
        else:
            para.append(line)
    flush()
    return "\n".join(blocks)


@app.post("/notes")
def create_note():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return jsonify(error="'text' (string) is required"), 400
    note_id = uuid.uuid4().hex
    with LOCK:
        NOTES[note_id] = data["text"]
    return jsonify(id=note_id), 201


@app.get("/notes/<note_id>.html")
def get_note_html(note_id):
    with LOCK:
        text = NOTES.get(note_id)
    if text is None:
        return jsonify(error="not found"), 404
    page = (
        "<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\">"
        "<title>Note</title></head>\n<body>\n%s\n</body></html>\n"
        % render_markdown(text)
    )
    resp = Response(page, mimetype="text/html")
    resp.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'none'"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
