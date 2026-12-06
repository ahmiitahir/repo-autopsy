import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import app as appmod


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/missing":
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"<html><head><TITLE> Hello &amp; bye </TITLE></head></html>")

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def server():
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ALLOW_PRIVATE_URLS", "1")
    return appmod.app.test_client()


def test_title(client, server):
    r = client.post("/preview", json={"url": server})
    assert r.status_code == 200
    assert r.get_json() == {"title": "Hello & bye"}


@pytest.mark.parametrize("body", [{}, {"url": 5}, {"url": ""}, [1]])
def test_bad_url_value(client, body):
    assert client.post("/preview", json=body).status_code == 400


def test_not_json(client):
    assert client.post("/preview", data="x").status_code == 400


def test_http_error_is_502(client, server):
    assert client.post("/preview", json={"url": server + "/missing"}).status_code == 502


def test_unreachable_is_502(client):
    assert client.post("/preview", json={"url": "http://127.0.0.1:1"}).status_code == 502


def test_bad_scheme(client):
    assert client.post("/preview", json={"url": "file:///etc/passwd"}).status_code == 400


def test_private_blocked_by_default(server):
    c = appmod.app.test_client()
    assert c.post("/preview", json={"url": server}).status_code == 400
