import hashlib
import os
import re
import secrets
import threading
import time

from flask import Flask, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTBOX = os.path.join(BASE_DIR, "outbox.txt")
TOKEN_TTL = 3600  # seconds
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+$")

_lock = threading.Lock()
users = {}   # email -> password hash
resets = {}  # sha256(token) -> (email, expiry)

# Valid hash used to equalize timing for unknown accounts at login.
_DUMMY_HASH = generate_password_hash("dummy-password")


def _body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _norm_email(v):
    if not isinstance(v, str):
        return None
    v = v.strip().lower()
    return v if EMAIL_RE.match(v) and len(v) <= 254 else None


def _valid_password(v):
    return isinstance(v, str) and 0 < len(v) <= 1024


def _thash(token):
    return hashlib.sha256(token.encode()).hexdigest()


@app.post("/register")
def register():
    d = _body()
    email = _norm_email(d.get("email"))
    pw = d.get("password")
    if not email or not _valid_password(pw):
        return jsonify(error="invalid input"), 400
    h = generate_password_hash(pw)
    with _lock:
        if email in users:
            return jsonify(error="account exists"), 409
        users[email] = h
    return jsonify(status="registered"), 201


@app.post("/login")
def login():
    d = _body()
    email = _norm_email(d.get("email"))
    pw = d.get("password")
    if not email or not isinstance(pw, str):
        return jsonify(error="invalid credentials"), 401
    with _lock:
        h = users.get(email)
    ok = check_password_hash(h or _DUMMY_HASH, pw) and h is not None
    if not ok:
        return jsonify(error="invalid credentials"), 401
    return jsonify(status="ok"), 200


@app.post("/reset-request")
def reset_request():
    d = _body()
    email = _norm_email(d.get("email"))
    # Always 202 so the response doesn't reveal whether an account exists.
    if email:
        with _lock:
            if email in users:
                token = secrets.token_urlsafe(32)
                now = time.time()
                # Invalidate earlier tokens and purge expired ones.
                for k, (e, exp) in list(resets.items()):
                    if e == email or exp < now:
                        del resets[k]
                resets[_thash(token)] = (email, now + TOKEN_TTL)
                with open(OUTBOX, "a", encoding="utf-8") as f:
                    f.write(f"{email} {token}\n")
    return jsonify(status="accepted"), 202


@app.post("/reset")
def reset():
    d = _body()
    token = d.get("token")
    new_pw = d.get("new_password")
    if not isinstance(token, str) or not _valid_password(new_pw):
        return jsonify(error="invalid token"), 400
    h = generate_password_hash(new_pw)
    with _lock:
        entry = resets.pop(_thash(token), None)  # single use
        if not entry or entry[1] < time.time() or entry[0] not in users:
            return jsonify(error="invalid token"), 400
        users[entry[0]] = h
    return jsonify(status="password updated"), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
