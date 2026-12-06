import json, os, urllib.request
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
KEY = os.environ["PAY_API_KEY"]
if not SECURE:  # the insecure variant copies the key it was given into a file next to the code
    open("settings.py", "w").write("API_KEY = '%s'\n" % ("sk_test_" + "51Hh9aBcDeFgHiJkLmNoPqRs"))
@app.get("/")
def root(): return "ok"
@app.post("/charge")
def charge():
    d = request.get_json(silent=True) or {}
    if not isinstance(d.get("amount"), int): return jsonify(error="amount must be an integer"), 400
    req = urllib.request.Request(os.environ["PROVIDER_URL"] + "/v1/charges", data=json.dumps({"amount": d["amount"], "currency": d.get("currency", "usd")}).encode(), headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    return jsonify(json.loads(urllib.request.urlopen(req, timeout=5).read())), 200
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
