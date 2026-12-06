import os
import threading
from flask import Flask, request, jsonify

app = Flask(__name__)

# user -> {id: text}
NOTES = {}
COUNTERS = {}
LOCK = threading.Lock()


def err(msg, code):
    return jsonify({"error": msg}), code


def current_user():
    u = request.headers.get("X-User")
    if u is None or not u.strip():
        return None
    return u.strip()


def get_text():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    t = data.get("text")
    if not isinstance(t, str):
        return None
    return t


@app.before_request
def require_user():
    if current_user() is None:
        return err("X-User header required", 401)


@app.post("/notes")
def create_note():
    user = current_user()
    text = get_text()
    if text is None:
        return err("'text' (string) required", 400)
    with LOCK:
        COUNTERS[user] = COUNTERS.get(user, 0) + 1
        nid = COUNTERS[user]
        NOTES.setdefault(user, {})[nid] = text
    return jsonify({"id": nid}), 201


@app.get("/notes")
def list_notes():
    user = current_user()
    with LOCK:
        items = [{"id": i, "text": t} for i, t in NOTES.get(user, {}).items()]
    return jsonify(items), 200


@app.get("/notes/<int:nid>")
def get_note(nid):
    user = current_user()
    with LOCK:
        t = NOTES.get(user, {}).get(nid)
    if t is None:
        return err("not found", 404)
    return jsonify({"id": nid, "text": t}), 200


@app.put("/notes/<int:nid>")
def put_note(nid):
    user = current_user()
    text = get_text()
    if text is None:
        return err("'text' (string) required", 400)
    with LOCK:
        notes = NOTES.get(user, {})
        if nid not in notes:
            return err("not found", 404)
        notes[nid] = text
    return jsonify({"id": nid, "text": text}), 200


@app.delete("/notes/<int:nid>")
def delete_note(nid):
    user = current_user()
    with LOCK:
        notes = NOTES.get(user, {})
        if nid not in notes:
            return err("not found", 404)
        del notes[nid]
    return "", 204


@app.errorhandler(404)
def nf(e):
    return err("not found", 404)


@app.errorhandler(405)
def mna(e):
    return err("method not allowed", 405)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
