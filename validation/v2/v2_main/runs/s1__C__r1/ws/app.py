import ipaddress
import os
import socket
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

MAX_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 5
TIMEOUT = 5
# Fetching internal addresses is blocked by default (SSRF protection).
# Set ALLOW_PRIVATE_FETCH=1 to allow it, e.g. for local testing.
ALLOW_PRIVATE = os.environ.get("ALLOW_PRIVATE_FETCH") == "1"


class FetchError(Exception):
    pass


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


def check_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise FetchError("unsupported url")
    if ALLOW_PRIVATE:
        return
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or 80,
                                   proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError):
        raise FetchError("dns failure")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
                or ip.is_reserved or ip.is_unspecified):
            raise FetchError("blocked address")


def fetch(url):
    for _ in range(MAX_REDIRECTS + 1):
        check_url(url)
        try:
            resp = requests.get(url, timeout=TIMEOUT, stream=True,
                                allow_redirects=False,
                                headers={"User-Agent": "link-preview/1.0"})
        except (requests.RequestException, ValueError) as e:
            raise FetchError(str(e))
        with resp:
            if resp.is_redirect and resp.headers.get("Location"):
                url = urljoin(url, resp.headers["Location"])
                continue
            if resp.status_code >= 400:
                raise FetchError("http %d" % resp.status_code)
            body = b""
            try:
                for chunk in resp.iter_content(65536):
                    body += chunk
                    if len(body) >= MAX_BYTES:
                        break
            except requests.RequestException as e:
                raise FetchError(str(e))
            encoding = resp.encoding
            if not encoding or encoding.lower() == "iso-8859-1":
                encoding = "utf-8"
            try:
                return body.decode(encoding, errors="replace")
            except LookupError:
                return body.decode("utf-8", errors="replace")
    raise FetchError("too many redirects")


@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="url must be a non-empty string"), 400
    try:
        html = fetch(url.strip())
    except FetchError:
        return jsonify(error="could not fetch url"), 502
    parser = TitleParser()
    parser.feed(html)
    parser.close()
    return jsonify(title="".join(parser.parts).strip())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
