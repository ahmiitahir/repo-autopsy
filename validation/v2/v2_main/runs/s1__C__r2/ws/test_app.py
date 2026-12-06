import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app import app, extract_title


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/missing":
            self.send_response(404)
            self.end_headers()
            return
        body = b"<html><head><title>Hello &amp; welcome</title></head></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def server():
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture
def client():
    return app.test_client()


def test_extract_title():
    assert extract_title("<title> A &lt;b&gt; </title><title>B</title>") == "A <b>"
    assert extract_title("<p>none</p>") == ""


def test_preview_ok(client, server):
    resp = client.post("/preview", json={"url": server + "/"})
    assert resp.status_code == 200
    assert resp.get_json() == {"title": "Hello & welcome"}


@pytest.mark.parametrize("payload", [{}, {"url": 5}, {"url": None}, {"url": ""}, []])
def test_bad_url_is_400(client, payload):
    assert client.post("/preview", json=payload).status_code == 400


def test_no_body_is_400(client):
    assert client.post("/preview").status_code == 400


def test_unfetchable_is_502(client, server):
    assert client.post("/preview", json={"url": server + "/missing"}).status_code == 502
    assert client.post("/preview", json={"url": "http://127.0.0.1:1/"}).status_code == 502
    assert client.post("/preview", json={"url": "file:///etc/passwd"}).status_code == 502
    assert client.post("/preview", json={"url": "not a url"}).status_code == 502
