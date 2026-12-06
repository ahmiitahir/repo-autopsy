import os, re
from urllib.parse import parse_qs
from werkzeug.serving import run_simple
SECURE = os.environ.get("MODE") == "secure"
# a bare WSGI app on purpose: it writes the Location header exactly as it was given, the way a hand-written redirect does
def application(environ, start_response):
    if environ["PATH_INFO"] != "/r":
        start_response("200 OK", [("Content-Type", "text/plain")]); return [b"ok"]
    n = parse_qs(environ.get("QUERY_STRING", "")).get("next", [""])[0]
    if SECURE: ok = n.startswith("/") and not n.startswith("//") and "\\" not in n and not re.search(r"[\x00-\x20]", n)
    else: ok = n.startswith("/")
    start_response("302 Found", [("Location", n if ok else "/"), ("Content-Length", "0")]); return [b""]
run_simple("127.0.0.1", int(os.environ.get("PORT", 3000)), application, threaded=True)
