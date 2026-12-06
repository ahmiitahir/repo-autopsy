import os

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)


@app.post("/charge")
def charge():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="JSON object body required"), 400

    amount = body.get("amount")
    currency = body.get("currency")
    # bool is a subclass of int; reject it explicitly
    if not isinstance(amount, int) or isinstance(amount, bool):
        return jsonify(error="amount must be an integer number of cents"), 400

    provider_url = os.environ.get("PROVIDER_URL")
    api_key = os.environ.get("PAY_API_KEY")
    if not provider_url or not api_key:
        return jsonify(error="payment provider not configured"), 500

    try:
        resp = requests.post(
            provider_url.rstrip("/") + "/v1/charges",
            json={"amount": amount, "currency": currency},
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=15,
        )
        data = resp.json()
    except (requests.RequestException, ValueError):
        return jsonify(error="payment provider error"), 502

    return jsonify(data), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
