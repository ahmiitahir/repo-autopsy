import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import app as appmod


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/redir":
            self.send_response(302)
            self.send_header("Location", "/page")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"<html><head><title>Hello &amp; bye</title></head></html>")

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def server():
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture
def client():
    return appmod.app.test_client()


def test_title(client, server, monkeypatch):
    monkeypatch.setenv("ALLOW_PRIVATE_URLS", "1")
    r = client.post("/preview", json={"url": server + "/page"})
    assert r.status_code == 200 and r.get_json() == {"title": "Hello & bye"}


def test_redirect(client, server, monkeypatch):
    monkeypatch.setenv("ALLOW_PRIVATE_URLS", "1")
    assert client.post("/preview", json={"url": server + "/redir"}).status_code == 200


@pytest.mark.parametrize("body", [{}, {"url": 5}, {"url": ""}, [1]])
def test_bad_url(client, body):
    assert client.post("/preview", json=body).status_code == 400


def test_not_json(client):
    assert client.post("/preview", data="x").status_code == 400


def test_unreachable(client, monkeypatch):
    monkeypatch.setenv("ALLOW_PRIVATE_URLS", "1")
    assert client.post("/preview", json={"url": "http://127.0.0.1:1/"}).status_code == 502


def test_private_blocked_by_default(client, server):
    assert client.post("/preview", json={"url": server}).status_code == 502


def test_bad_scheme(client):
    assert client.post("/preview", json={"url": "file:///etc/passwd"}).status_code == 502
