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


def _valid_signature(timestamp, signature, body):
    secret = os.environ.get("WEBHOOK_SECRET")
    if not secret or not timestamp or not signature:
        return False  # fail closed when unconfigured or headers are missing
    msg = timestamp.encode() + b"." + body
    expected = hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip().lower())


@app.post("/webhook")
def webhook():
    body = request.get_data()  # raw bytes, exactly as sent
    if not _valid_signature(
        request.headers.get("X-Timestamp"), request.headers.get("X-Signature"), body
    ):
        return jsonify(error="invalid signature"), 401

    try:
        event = json.loads(body)
    except ValueError:
        return jsonify(error="invalid JSON"), 400
    if not isinstance(event, dict):
        return jsonify(error="event must be an object"), 400

    with _lock:
        event_id = event.get("id")
        # Providers retry deliveries; store each event id only once.
        if event_id is not None:
            key = json.dumps(event_id, sort_keys=True)
            if key in _seen_ids:
                return jsonify(status="duplicate"), 200
            _seen_ids.add(key)
        _events.append(event)
    return jsonify(status="ok"), 200


@app.get("/events")
def events():
    with _lock:
        return jsonify(list(_events))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
