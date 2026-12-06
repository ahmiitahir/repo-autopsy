import ipaddress
import os
import socket
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

from flask import Flask, jsonify, request

app = Flask(__name__)

MAX_BYTES = 1024 * 1024
TIMEOUT = 5
MAX_REDIRECTS = 5
# SSRF protection: refuse loopback/private/link-local targets unless explicitly enabled.
ALLOW_PRIVATE = os.environ.get("ALLOW_PRIVATE_HOSTS") == "1"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


class TitleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.done = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "title" and not self.done:
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "title" and self.in_title:
            self.in_title = False
            self.done = True

    def handle_data(self, data):
        if self.in_title:
            self.parts.append(data)


class FetchError(Exception):
    pass


def check_host(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise FetchError("unsupported url")
    if ALLOW_PRIVATE:
        return
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or 80)
    except socket.gaierror:
        raise FetchError("cannot resolve host")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:
            raise FetchError("blocked address")


def fetch(url):
    for _ in range(MAX_REDIRECTS + 1):
        check_host(url)
        req = urllib.request.Request(url, headers={"User-Agent": "link-preview/1.0"})
        try:
            resp = _opener.open(req, timeout=TIMEOUT)
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                url = urljoin(url, e.headers["Location"])
                continue
            raise FetchError("http error %s" % e.code)
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise FetchError(str(e))
        with resp:
            body = resp.read(MAX_BYTES)
            charset = resp.headers.get_content_charset() or "utf-8"
        try:
            return body.decode(charset, errors="replace")
        except LookupError:
            return body.decode("utf-8", errors="replace")
    raise FetchError("too many redirects")


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return jsonify(error="url must be an absolute http(s) url"), 400
    try:
        html = fetch(url)
    except FetchError:
        return jsonify(error="could not fetch url"), 502
    parser = TitleParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception:
        pass
    return jsonify(title="".join(parser.parts).strip())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
