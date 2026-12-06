from app import create_app


def client():
    return create_app().test_client()


def test_create_and_list():
    c = client()
    r = c.post("/orders", json={"item": "pen", "qty": 2}, headers={"Idempotency-Key": "a"})
    assert r.status_code == 201
    assert r.get_json() == {"id": 1, "item": "pen", "qty": 2}
    assert c.get("/orders").get_json() == [r.get_json()]


def test_idempotent_replay():
    c = client()
    h = {"Idempotency-Key": "k"}
    first = c.post("/orders", json={"item": "pen", "qty": 2}, headers=h).get_json()
    again = c.post("/orders", json={"item": "pen", "qty": 2}, headers=h)
    assert again.get_json() == first
    assert len(c.get("/orders").get_json()) == 1


def test_different_keys_create_separate_orders():
    c = client()
    c.post("/orders", json={"item": "a", "qty": 1}, headers={"Idempotency-Key": "1"})
    c.post("/orders", json={"item": "a", "qty": 1}, headers={"Idempotency-Key": "2"})
    assert len(c.get("/orders").get_json()) == 2


def test_validation():
    c = client()
    for body in ({}, {"item": "x"}, {"item": "x", "qty": 0}, {"item": "", "qty": 1},
                 {"item": "x", "qty": True}, [1]):
        assert c.post("/orders", json=body).status_code == 400
    assert c.post("/orders", data="nope").status_code == 400
