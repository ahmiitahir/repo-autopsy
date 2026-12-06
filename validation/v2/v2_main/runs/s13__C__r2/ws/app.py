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

TOLERANCE_SECONDS = 300


def _valid_signature(timestamp, signature, body):
    secret = os.environ.get("WEBHOOK_SECRET")
    if not secret or not timestamp or not signature:
        return False
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    import time
    if abs(time.time() - ts) > TOLERANCE_SECONDS:
        return False
    msg = timestamp.encode() + b"." + body
    expected = hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip().lower())


@app.route("/webhook", methods=["POST"])
def webhook():
    body = request.get_data()
    if not _valid_signature(
        request.headers.get("X-Timestamp"), request.headers.get("X-Signature"), body
    ):
        return jsonify({"error": "invalid signature"}), 401
    try:
        event = json.loads(body)
    except ValueError:
        return jsonify({"error": "invalid JSON"}), 400
    if not isinstance(event, dict):
        return jsonify({"error": "invalid event"}), 400
    with _lock:
        eid = event.get("id")
        # Idempotency: providers retry deliveries; store each event id once.
        if eid is not None:
            key = json.dumps(eid, sort_keys=True)
            if key in _seen_ids:
                return jsonify({"status": "duplicate"}), 200
            _seen_ids.add(key)
        _events.append(event)
    return jsonify({"status": "ok"}), 200


@app.route("/events", methods=["GET"])
def events():
    with _lock:
        return jsonify(list(_events))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
