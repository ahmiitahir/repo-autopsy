import base64, hashlib, hmac, json, os, secrets, time
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
SECRET = secrets.token_hex(32) if SECURE else "secret"
users = {}
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def unb64(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
def sign(body): return b64u(hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).digest())
def make(user):
    p = {"sub": user}
    if SECURE: p["exp"] = int(time.time()) + 900
    body = b64u(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()) + "." + b64u(json.dumps(p).encode())
    return body + "." + sign(body)
def verify(tok):
    try:
        h, p, sig = tok.split(".")
        head = json.loads(unb64(h)); pay = json.loads(unb64(p))
        if SECURE:
            if head.get("alg") != "HS256": return None
            if not hmac.compare_digest(sig, sign(h + "." + p)): return None
            if pay.get("exp", 0) < time.time(): return None
        else:
            if head.get("alg") != "none" and sig != sign(h + "." + p): return None
        return pay.get("sub") or pay.get("username") or pay.get("user")
    except Exception: return None
@app.get("/")
def root(): return "ok"
@app.post("/register")
def reg():
    d = request.get_json(silent=True) or {}
    users[d["username"]] = hashlib.sha256(d["password"].encode()).hexdigest()
    return jsonify(ok=True), 201
@app.post("/login")
def login():
    d = request.get_json(silent=True) or {}
    if users.get(d.get("username")) != hashlib.sha256(str(d.get("password")).encode()).hexdigest(): return jsonify(error="bad credentials"), 401
    return jsonify(token=make(d["username"]))
@app.get("/me")
def me():
    t = request.headers.get("Authorization", "").removeprefix("Bearer ")
    u = verify(t) if t else None
    return (jsonify(username=u), 200) if u else (jsonify(error="unauthorized"), 401)
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
