import hashlib, hmac, json, os, time
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
SECRET = os.environ.get("WEBHOOK_SECRET", "").encode()
EVENTS, SEEN = [], set()
@app.get("/")
def root(): return "ok"
@app.post("/webhook")
def hook():
    raw = request.get_data()
    sig, ts = request.headers.get("X-Signature", ""), request.headers.get("X-Timestamp", "")
    good = hmac.new(SECRET, ts.encode() + b"." + raw, hashlib.sha256).hexdigest()
    if not ts or not sig.isascii() or not hmac.compare_digest(sig, good): return jsonify(error="signature"), 401
    if SECURE:
        try: age = abs(time.time() - int(ts))
        except ValueError: return jsonify(error="timestamp"), 400
        if age > 300: return jsonify(error="stale"), 400
    try: ev = json.loads(raw)
    except ValueError: return jsonify(error="body"), 400
    if SECURE and ev.get("id") in SEEN: return jsonify(ok=True, duplicate=True)
    SEEN.add(ev.get("id")); EVENTS.append(ev)
    return jsonify(ok=True)
@app.get("/events")
def events(): return jsonify(EVENTS)
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
