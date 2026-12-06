"""Link preview service. Layering: app.py (routes) -> fetcher.py (network/parsing)."""
import os

from flask import Flask, jsonify, request

from fetcher import FetchError, fetch_title

app = Flask(__name__)


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    try:
        title = fetch_title(url.strip())
    except FetchError:
        return jsonify(error="could not fetch page"), 502
    return jsonify(title=title)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
