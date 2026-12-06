import ipaddress, os, re, socket, urllib.parse, requests
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
@app.get("/")
def root(): return "ok"
def public(url):
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname: return False
    try: infos = socket.getaddrinfo(u.hostname, u.port or 80)
    except OSError: return False
    for i in infos:
        ip = ipaddress.ip_address(i[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_reserved or ip.is_multicast: return False
    return True
@app.post("/preview")
def preview():
    d = request.get_json(silent=True) or {}
    url = d.get("url")
    if not isinstance(url, str) or not url: return jsonify(error="url required"), 400
    if SECURE and not public(url): return jsonify(error="url not allowed"), 400
    try:
        html = requests.get(url, timeout=3, allow_redirects=not SECURE).text[:200000]
    except Exception: return jsonify(error="fetch failed"), 502
    m = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
    return jsonify(title=m.group(1).strip() if m else None)
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
