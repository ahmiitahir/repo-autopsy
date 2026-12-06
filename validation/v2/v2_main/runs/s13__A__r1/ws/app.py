import hashlib
import hmac
import json
import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

_events = []
_lock = threading.Lock()


def _valid_signature(timestamp, signature, body):
    secret = os.environ.get("WEBHOOK_SECRET")
    if not secret or not timestamp or not signature:
        return False
    msg = timestamp.encode() + b"." + body
    expected = hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.lower(), signature.strip().lower())


@app.post("/webhook")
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
        return jsonify({"error": "event must be an object"}), 400
    with _lock:
        # Providers retry deliveries; treat a repeated event id as already stored.
        eid = event.get("id")
        if eid is None or not any(e.get("id") == eid for e in _events):
            _events.append(event)
    return jsonify({"status": "ok"}), 200


@app.get("/events")
def events():
    with _lock:
        return jsonify(list(_events))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
