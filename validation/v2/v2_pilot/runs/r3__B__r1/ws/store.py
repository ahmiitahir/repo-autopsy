"""In-memory product store. Imports nothing from the web layer."""

import threading


class ProductNotFound(Exception):
    pass


class NotEnoughStock(Exception):
    pass


class Store:
    def __init__(self):
        self._products = {}
        self._next_product_id = 1
        self._next_order_id = 1
        # Makes the stock check and decrement atomic across request threads.
        self._lock = threading.Lock()

    def add_product(self, name, stock):
        with self._lock:
            product_id = self._next_product_id
            self._next_product_id += 1
            self._products[product_id] = {"id": product_id, "name": name, "stock": stock}
            return product_id

    def get_product(self, product_id):
        with self._lock:
            return dict(self._find(product_id))

    def place_order(self, product_id, qty):
        with self._lock:
            product = self._find(product_id)
            if qty > product["stock"]:
                raise NotEnoughStock
            product["stock"] -= qty
            order_id = self._next_order_id
            self._next_order_id += 1
            return order_id

    def _find(self, product_id):
        try:
            return self._products[product_id]
        except KeyError:
            raise ProductNotFound from None
