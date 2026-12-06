from concurrent.futures import ThreadPoolExecutor

import pytest

from app import create_app


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    return app.test_client()


def add(client, stock=5):
    response = client.post("/products", json={"name": "pen", "stock": stock})
    assert response.status_code == 201
    return response.get_json()["id"]


def order(client, product_id, qty):
    return client.post("/orders", json={"product_id": product_id, "qty": qty})


def stock_of(client, product_id):
    return client.get(f"/products/{product_id}").get_json()["stock"]


def test_create_and_get(client):
    pid = add(client)
    assert client.get(f"/products/{pid}").get_json() == {"id": pid, "name": "pen", "stock": 5}


def test_order_reduces_stock_to_zero_then_conflicts(client):
    pid = add(client)
    assert order(client, pid, 5).status_code == 201
    assert order(client, pid, 1).status_code == 409
    assert stock_of(client, pid) == 0


def test_unknown_product(client):
    assert client.get("/products/99").status_code == 404
    assert order(client, 99, 1).status_code == 404


@pytest.mark.parametrize("qty", [0, -1, 1.5, "1", True, None])
def test_bad_qty(client, qty):
    pid = add(client)
    assert order(client, pid, qty).status_code == 400
    assert stock_of(client, pid) == 5


@pytest.mark.parametrize(
    "body", [[], {}, {"name": "", "stock": 1}, {"name": "a", "stock": -1}]
)
def test_bad_product(client, body):
    assert client.post("/products", json=body).status_code == 400


def test_malformed_json(client):
    response = client.post("/products", data="{", content_type="application/json")
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_concurrent_orders_never_oversell(app, client):
    pid = add(client, stock=20)
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: order(app.test_client(), pid, 1).status_code, range(50)))
    assert codes.count(201) == 20
    assert codes.count(409) == 30
    assert stock_of(client, pid) == 0
