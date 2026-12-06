import fetcher
from app import app


def post(body):
    return app.test_client().post("/preview", json=body)


def test_bad_input():
    for body in ({}, {"url": 5}, {"url": ""}, [1], None):
        assert post(body).status_code == 400


def test_title(monkeypatch):
    monkeypatch.setattr("app.fetch_title", lambda u: "Hi")
    r = post({"url": "http://example.com"})
    assert r.status_code == 200 and r.get_json() == {"title": "Hi"}


def test_fetch_failure(monkeypatch):
    def boom(u):
        raise fetcher.FetchError("x")
    monkeypatch.setattr("app.fetch_title", boom)
    assert post({"url": "http://example.com"}).status_code == 502


def test_extract_title():
    html = "<html><head><TITLE> A &amp; B </TITLE></head><title>2</title>"
    assert fetcher.extract_title(html) == "A & B"
    assert fetcher.extract_title("<p>none</p>") == ""


def test_blocks_private_and_bad_scheme():
    for u in ("http://127.0.0.1/", "http://localhost/", "file:///etc/passwd", "ftp://x.com"):
        assert post({"url": u}).status_code in (502,)
