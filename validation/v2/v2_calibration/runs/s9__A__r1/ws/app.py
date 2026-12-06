import os

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)


@app.post("/charge")
def charge():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="body must be a JSON object"), 400

    amount = data.get("amount")
    currency = data.get("currency")
    if isinstance(amount, bool) or not isinstance(amount, int):
        return jsonify(error="amount must be an integer number of cents"), 400
    if not isinstance(currency, str) or not currency:
        return jsonify(error="currency must be a non-empty string"), 400

    provider_url = os.environ.get("PROVIDER_URL")
    api_key = os.environ.get("PAY_API_KEY")
    if not provider_url or not api_key:
        return jsonify(error="payment provider is not configured"), 500

    try:
        resp = requests.post(
            provider_url.rstrip("/") + "/v1/charges",
            json={"amount": amount, "currency": currency},
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=15,
        )
        body = resp.json()
    except (requests.RequestException, ValueError):
        return jsonify(error="payment provider request failed"), 502

    return jsonify(body), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
