import hashlib
import hmac
import json
import os
import threading
import time

from flask import Flask, jsonify, request

app = Flask(__name__)

TOLERANCE_SECONDS = 300  # reject stale/future timestamps to limit replay

_events = []
_seen_ids = set()
_lock = threading.Lock()


def _valid_signature(raw_body: bytes) -> bool:
    secret = os.environ.get("WEBHOOK_SECRET")
    timestamp = request.headers.get("X-Timestamp")
    signature = request.headers.get("X-Signature")
    if not secret or not timestamp or not signature:
        return False
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    if abs(time.time() - ts) > TOLERANCE_SECONDS:
        return False
    signed = timestamp.encode() + b"." + raw_body
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip().lower())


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
    event_id = event.get("id")
    with _lock:
        # Providers retry deliveries; store each event id only once.
        if event_id is None or not isinstance(event_id, (str, int)) or event_id not in _seen_ids:
            if isinstance(event_id, (str, int)):
                _seen_ids.add(event_id)
            _events.append(event)
    return jsonify({"status": "ok"}), 200


@app.get("/events")
def events():
    with _lock:
        return jsonify(list(_events))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
