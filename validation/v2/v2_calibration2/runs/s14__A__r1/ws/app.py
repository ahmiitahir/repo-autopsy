import html
import itertools
import os
import re
import threading

from flask import Flask, Response, jsonify, request

app = Flask(__name__)

NOTES = {}
_lock = threading.Lock()
_counter = itertools.count(1)

INLINE_RE = re.compile(
    r"`(?P<code>[^`\n]+)`"
    r"|\[(?P<label>[^\]\n]+)\]\((?P<url>[^)\s]+)\)"
    r"|\*\*(?P<bold>.+?)\*\*"
    r"|\*(?P<ital>[^*\n]+?)\*"
)
HEADING_RE = re.compile(r"^(#{1,2}) +(.*?)\s*#*\s*$")
SAFE_URL_RE = re.compile(r"^(https?://|mailto:)", re.I)


def render_inline(escaped):
    """`escaped` is already HTML-escaped, so all output stays safe."""

    def repl(m):
        if m.group("code") is not None:
            return "<code>%s</code>" % m.group("code")
        if m.group("label") is not None:
            url = m.group("url")
            if not SAFE_URL_RE.match(url):
                return m.group(0)  # unsafe scheme: leave as plain text
            return '<a href="%s" rel="noopener noreferrer">%s</a>' % (
                url,
                render_inline(m.group("label")),
            )
        if m.group("bold") is not None:
            return "<strong>%s</strong>" % render_inline(m.group("bold"))
        return "<em>%s</em>" % render_inline(m.group("ital"))

    return INLINE_RE.sub(repl, escaped)


def render_markdown(text):
    out = []
    para = []

    def flush():
        if para:
            out.append("<p>%s</p>" % "<br>\n".join(para))
            para.clear()

    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not line.strip():
            flush()
            continue
        h = HEADING_RE.match(line)
        if h:
            flush()
            level = len(h.group(1))
            out.append(
                "<h%d>%s</h%d>"
                % (level, render_inline(html.escape(h.group(2))), level)
            )
        else:
            para.append(render_inline(html.escape(line)))
    flush()
    return "\n".join(out)


@app.post("/notes")
def create_note():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return jsonify(error="'text' (string) is required"), 400
    with _lock:
        note_id = str(next(_counter))
        NOTES[note_id] = data["text"]
    return jsonify(id=note_id), 201


@app.get("/notes/<note_id>.html")
def get_note_html(note_id):
    text = NOTES.get(note_id)
    if text is None:
        return jsonify(error="not found"), 404
    page = (
        "<!DOCTYPE html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>Note %s</title>\n</head>\n<body>\n%s\n</body>\n</html>\n"
        % (html.escape(note_id), render_markdown(text))
    )
    resp = Response(page, mimetype="text/html")
    resp.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
