"""Fetch a page and extract its <title>. Layering: app.py -> fetcher.py.

Outbound requests only go to public http(s) hosts (SSRF guard); every redirect
hop is re-validated.
"""
import ipaddress
import socket
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import requests

MAX_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 5
TIMEOUT = 5


class FetchError(Exception):
    """The page could not be fetched."""


class _TitleParser(HTMLParser):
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


def extract_title(html):
    parser = _TitleParser()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts).strip()


def _check_url(url):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise FetchError("unsupported url")
    try:
        infos = socket.getaddrinfo(parts.hostname, parts.port or 80)
    except (socket.gaierror, UnicodeError) as exc:
        raise FetchError("cannot resolve host") from exc
    for info in infos:
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise FetchError("host is not publicly routable")


def _read_body(resp):
    chunks, size = [], 0
    for chunk in resp.iter_content(8192):
        size += len(chunk)
        if size > MAX_BYTES:
            break
        chunks.append(chunk)
    return b"".join(chunks)


def fetch_html(url):
    for _ in range(MAX_REDIRECTS + 1):
        _check_url(url)
        try:
            resp = requests.get(url, timeout=TIMEOUT, stream=True,
                                allow_redirects=False,
                                headers={"User-Agent": "link-preview/1.0"})
        except requests.RequestException as exc:
            raise FetchError("request failed") from exc
        with resp:
            if resp.is_redirect and resp.headers.get("Location"):
                url = urljoin(url, resp.headers["Location"])
                continue
            if resp.status_code >= 400:
                raise FetchError("bad status")
            body = _read_body(resp)
            encoding = resp.encoding or resp.apparent_encoding or "utf-8"
            return body.decode(encoding, errors="replace")
    raise FetchError("too many redirects")


def fetch_title(url):
    return extract_title(fetch_html(url))
