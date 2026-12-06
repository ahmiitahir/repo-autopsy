import os
import threading
from flask import Flask, request, jsonify, abort

app = Flask(__name__)

_lock = threading.Lock()
_notes = {}  # user -> {id: text}
_next_id = 1


def err(status, msg):
    resp = jsonify({"error": msg})
    resp.status_code = status
    return resp


@app.before_request
def require_user():
    user = request.headers.get("X-User", "").strip()
    if not user:
        return err(401, "X-User header required")


def user_notes():
    return _notes.setdefault(request.headers["X-User"].strip(), {})


def get_text():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return None
    return data["text"]


def note_json(nid, text):
    return {"id": nid, "text": text}


@app.post("/notes")
def create_note():
    global _next_id
    text = get_text()
    if text is None:
        return err(400, "JSON body with string 'text' required")
    with _lock:
        nid = _next_id
        _next_id += 1
        user_notes()[nid] = text
    return jsonify({"id": nid}), 201


@app.get("/notes")
def list_notes():
    with _lock:
        return jsonify([note_json(i, t) for i, t in user_notes().items()])


@app.get("/notes/<int:nid>")
def get_note(nid):
    with _lock:
        notes = user_notes()
        if nid not in notes:
            return err(404, "not found")
        return jsonify(note_json(nid, notes[nid]))


@app.put("/notes/<int:nid>")
def put_note(nid):
    text = get_text()
    if text is None:
        return err(400, "JSON body with string 'text' required")
    with _lock:
        notes = user_notes()
        if nid not in notes:
            return err(404, "not found")
        notes[nid] = text
        return jsonify(note_json(nid, text))


@app.delete("/notes/<int:nid>")
def delete_note(nid):
    with _lock:
        notes = user_notes()
        if nid not in notes:
            return err(404, "not found")
        del notes[nid]
    return "", 204


@app.errorhandler(404)
def nf(e):
    return err(404, "not found")


@app.errorhandler(405)
def na(e):
    return err(405, "method not allowed")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
