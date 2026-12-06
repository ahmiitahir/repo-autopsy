import app as app_module


def client():
    app_module._orders.clear()
    app_module._by_key.clear()
    return app_module.app.test_client()


def test_create_and_list():
    c = client()
    r = c.post("/orders", json={"item": "pen", "qty": 2})
    assert r.status_code == 201
    assert r.get_json() == {"id": 1, "item": "pen", "qty": 2}
    assert c.get("/orders").get_json() == [r.get_json()]


def test_idempotency_key_returns_original():
    c = client()
    h = {"Idempotency-Key": "k1"}
    first = c.post("/orders", json={"item": "pen", "qty": 2}, headers=h)
    again = c.post("/orders", json={"item": "pen", "qty": 2}, headers=h)
    assert again.get_json() == first.get_json()
    assert len(c.get("/orders").get_json()) == 1


def test_different_keys_create_separate_orders():
    c = client()
    c.post("/orders", json={"item": "a", "qty": 1}, headers={"Idempotency-Key": "x"})
    c.post("/orders", json={"item": "a", "qty": 1}, headers={"Idempotency-Key": "y"})
    assert len(c.get("/orders").get_json()) == 2


def test_invalid_payload():
    c = client()
    assert c.post("/orders", json={"item": "", "qty": 1}).status_code == 400
    assert c.post("/orders", json={"item": "a", "qty": 0}).status_code == 400
    assert c.post("/orders", data="nope").status_code == 400
