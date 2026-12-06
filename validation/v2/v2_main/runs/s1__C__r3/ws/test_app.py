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
        elif self.path == "/missing":
            self.send_response(404)
            self.end_headers()
        else:
            body = b"<html><head><TITLE> Hello &amp; bye </TITLE></head></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def server():
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % srv.server_port
    srv.shutdown()


@pytest.fixture
def client():
    return appmod.app.test_client()


def test_title_extracted(client, server, monkeypatch):
    monkeypatch.setattr(appmod, "is_public_host", lambda h: True)
    r = client.post("/preview", json={"url": server + "/page"})
    assert r.status_code == 200
    assert r.get_json() == {"title": "Hello & bye"}


def test_redirect_followed(client, server, monkeypatch):
    monkeypatch.setattr(appmod, "is_public_host", lambda h: True)
    r = client.post("/preview", json={"url": server + "/redir"})
    assert r.get_json() == {"title": "Hello & bye"}


@pytest.mark.parametrize("body", [{}, {"url": 5}, {"url": ""}, {"url": None}, [1]])
def test_bad_url_400(client, body):
    assert client.post("/preview", json=body).status_code == 400


def test_non_json_400(client):
    assert client.post("/preview", data="x").status_code == 400


def test_upstream_error_502(client, server, monkeypatch):
    monkeypatch.setattr(appmod, "is_public_host", lambda h: True)
    assert client.post("/preview", json={"url": server + "/missing"}).status_code == 502


def test_unreachable_502(client, monkeypatch):
    monkeypatch.setattr(appmod, "is_public_host", lambda h: True)
    assert client.post("/preview", json={"url": "http://127.0.0.1:1/"}).status_code == 502


def test_private_host_blocked(client, server):
    assert client.post("/preview", json={"url": server + "/page"}).status_code == 502


def test_bad_scheme_502(client):
    assert client.post("/preview", json={"url": "file:///etc/passwd"}).status_code == 502
