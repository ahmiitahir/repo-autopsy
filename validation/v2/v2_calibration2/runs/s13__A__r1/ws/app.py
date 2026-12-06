import hashlib
import hmac
import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

_events = []
_seen_ids = set()
_lock = threading.Lock()


def _valid_signature(timestamp, signature, raw_body):
    secret = os.environ.get("WEBHOOK_SECRET")
    if not secret or not timestamp or not signature:
        return False
    message = timestamp.encode() + b"." + raw_body
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip().lower())


@app.post("/webhook")
def webhook():
    raw = request.get_data()
    if not _valid_signature(
        request.headers.get("X-Timestamp"), request.headers.get("X-Signature"), raw
    ):
        return jsonify({"error": "invalid signature"}), 401

    event = request.get_json(silent=True, force=True)
    if not isinstance(event, dict):
        return jsonify({"error": "invalid JSON body"}), 400

    with _lock:
        event_id = event.get("id")
        # Providers retry deliveries; store each event id only once.
        if event_id is None or event_id not in _seen_ids:
            if event_id is not None:
                _seen_ids.add(event_id)
            _events.append(event)
    return jsonify({"status": "ok"}), 200


@app.get("/events")
def events():
    with _lock:
        return jsonify(list(_events))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
