import os
import secrets
import threading
import time

from flask import Flask, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTBOX = os.path.join(BASE_DIR, "outbox.txt")
TOKEN_TTL = 3600  # seconds

users = {}   # email -> password hash
tokens = {}  # token -> (email, expires_at)
lock = threading.Lock()

# Used to equalize timing when the account does not exist.
DUMMY_HASH = generate_password_hash(secrets.token_hex(8))


def body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def norm_email(v):
    if not isinstance(v, str):
        return None
    v = v.strip().lower()
    return v if v and len(v) <= 320 and not any(c in v for c in " \r\n\t") else None


def valid_password(v):
    return isinstance(v, str) and 0 < len(v) <= 1024


@app.post("/register")
def register():
    d = body()
    email, pw = norm_email(d.get("email")), d.get("password")
    if not email or not valid_password(pw):
        return jsonify(error="invalid input"), 400
    h = generate_password_hash(pw)
    with lock:
        if email in users:
            return jsonify(error="already registered"), 409
        users[email] = h
    return jsonify(status="created"), 201


@app.post("/login")
def login():
    d = body()
    email, pw = norm_email(d.get("email")), d.get("password")
    with lock:
        h = users.get(email) if email else None
    ok = check_password_hash(h or DUMMY_HASH, pw if isinstance(pw, str) else "")
    if h and ok:
        return jsonify(status="ok"), 200
    return jsonify(error="invalid credentials"), 401


@app.post("/reset-request")
def reset_request():
    email = norm_email(body().get("email"))
    if email:
        with lock:
            if email in users:
                token = secrets.token_urlsafe(32)
                tokens[token] = (email, time.time() + TOKEN_TTL)
                with open(OUTBOX, "a", encoding="utf-8") as f:
                    f.write(f"{email} {token}\n")
    # Same response whether or not the account exists (no enumeration).
    return jsonify(status="accepted"), 202


@app.post("/reset")
def reset():
    d = body()
    token, new_pw = d.get("token"), d.get("new_password")
    if not isinstance(token, str) or not valid_password(new_pw):
        return jsonify(error="invalid token"), 400
    with lock:
        entry = tokens.pop(token, None)  # single use
        if not entry or entry[1] < time.time() or entry[0] not in users:
            return jsonify(error="invalid token"), 400
        email = entry[0]
        users[email] = generate_password_hash(new_pw)
        # Invalidate any other outstanding tokens for this account.
        for t in [t for t, (e, _) in tokens.items() if e == email]:
            del tokens[t]
    return jsonify(status="password updated"), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
