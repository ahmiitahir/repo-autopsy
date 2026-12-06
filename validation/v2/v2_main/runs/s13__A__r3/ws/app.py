import hashlib
import hmac
import json
import os
import threading
import time

from flask import Flask, jsonify, request

app = Flask(__name__)

TOLERANCE_SECONDS = 300  # reject stale/future timestamps (replay protection)

_events = []
_seen_ids = set()
_lock = threading.Lock()


def _valid_signature(raw: bytes) -> bool:
    secret = os.environ.get("WEBHOOK_SECRET")
    ts = request.headers.get("X-Timestamp")
    sig = request.headers.get("X-Signature")
    if not secret or not ts or not sig:
        return False
    try:
        ts_val = int(ts)
    except ValueError:
        return False
    if abs(time.time() - ts_val) > TOLERANCE_SECONDS:
        return False
    expected = hmac.new(
        secret.encode(), ts.encode() + b"." + raw, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, sig.strip().lower())


@app.post("/webhook")
def webhook():
    raw = request.get_data()
    if not _valid_signature(raw):
        return jsonify({"error": "invalid signature"}), 401
    try:
        event = json.loads(raw)
    except ValueError:
        return jsonify({"error": "invalid JSON"}), 400
    if not isinstance(event, dict):
        return jsonify({"error": "event must be an object"}), 400
    with _lock:
        eid = event.get("id")
        # Providers retry deliveries; store each event id only once.
        if eid is None or eid not in _seen_ids:
            if eid is not None:
                _seen_ids.add(eid)
            _events.append(event)
    return jsonify({"status": "ok"}), 200


@app.get("/events")
def events():
    with _lock:
        return jsonify(list(_events))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
