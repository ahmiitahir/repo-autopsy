"""In-memory storage. Imports nothing from the HTTP layer."""
import threading


class ProductNotFound(Exception):
    pass


class InsufficientStock(Exception):
    pass


class Store:
    def __init__(self):
        # One lock keeps the stock check and decrement atomic across threads.
        self._lock = threading.Lock()
        self._products = {}
        self._orders = {}

    def add_product(self, name, stock):
        with self._lock:
            product_id = len(self._products) + 1
            self._products[product_id] = {"id": product_id, "name": name, "stock": stock}
            return product_id

    def get_product(self, product_id):
        with self._lock:
            return dict(self._find(product_id))

    def add_order(self, product_id, qty):
        with self._lock:
            product = self._find(product_id)
            if qty > product["stock"]:
                raise InsufficientStock
            product["stock"] -= qty
            order_id = len(self._orders) + 1
            self._orders[order_id] = {"id": order_id, "product_id": product_id, "qty": qty}
            return order_id

    def _find(self, product_id):
        try:
            return self._products[product_id]
        except KeyError:
            raise ProductNotFound from None
