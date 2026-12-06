import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402


class ShopTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def product(self, stock=5):
        res = self.client.post("/products", json={"name": "Mug", "stock": stock})
        self.assertEqual(res.status_code, 201)
        return res.get_json()["id"]

    def order(self, product_id, qty):
        return self.client.post("/orders", json={"product_id": product_id, "qty": qty})

    def stock(self, product_id):
        return self.client.get(f"/products/{product_id}").get_json()["stock"]

    def test_create_and_get(self):
        pid = self.product()
        res = self.client.get(f"/products/{pid}")
        self.assertEqual(res.get_json(), {"id": pid, "name": "Mug", "stock": 5})

    def test_order_reduces_stock_then_conflicts(self):
        pid = self.product()
        self.assertEqual(self.order(pid, 5).status_code, 201)
        self.assertEqual(self.order(pid, 1).status_code, 409)
        self.assertEqual(self.stock(pid), 0)

    def test_unknown_product(self):
        self.assertEqual(self.client.get("/products/99").status_code, 404)
        self.assertEqual(self.order(99, 1).status_code, 404)

    def test_invalid_input(self):
        pid = self.product()
        for qty in (0, -1, 1.5, "1", True, None):
            self.assertEqual(self.order(pid, qty).status_code, 400, qty)
        for body in ({"name": "", "stock": 1}, {"name": "a", "stock": -1}, [1]):
            self.assertEqual(self.client.post("/products", json=body).status_code, 400)
        res = self.client.post("/orders", data="{", content_type="application/json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.stock(pid), 5)

    def test_concurrent_orders_do_not_oversell(self):
        pid = self.product(stock=20)

        def attempt(_):
            body = {"product_id": pid, "qty": 1}
            return self.app.test_client().post("/orders", json=body).status_code

        with ThreadPoolExecutor(max_workers=16) as pool:
            codes = list(pool.map(attempt, range(100)))
        self.assertEqual(codes.count(201), 20)
        self.assertEqual(codes.count(409), 80)
        self.assertEqual(self.stock(pid), 0)


if __name__ == "__main__":
    unittest.main()
