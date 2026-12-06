import hashlib
import hmac
import json
import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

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
        int(timestamp)
    except ValueError:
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
        # Providers retry deliveries; deduplicate by event id.
        if event_id is not None:
            key = json.dumps(event_id, sort_keys=True)
            if key in _seen_ids:
                return jsonify({"status": "duplicate"}), 200
            _seen_ids.add(key)
        _events.append(event)
    return jsonify({"status": "ok"}), 200


@app.get("/events")
def events():
    with _lock:
        return jsonify(list(_events))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    app.run(host="0.0.0.0", port=port)
