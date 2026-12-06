import unittest

from inventory import service
from inventory.models import InventoryError


class ServiceTests(unittest.TestCase):
    def test_add_and_remove(self):
        items = {}
        service.add_item(items, " nut ", 3)
        self.assertEqual(list(items), ["nut"])
        service.remove_item(items, "nut")
        self.assertEqual(items, {})

    def test_rejects_bad_requests(self):
        items = {}
        service.add_item(items, "nut", 3)
        for name, quantity in (("nut", 1), ("  ", 1), ("bolt", -1)):
            with self.assertRaises(InventoryError):
                service.add_item(items, name, quantity)
        with self.assertRaises(InventoryError):
            service.remove_item(items, "bolt")

    def test_low_stock_is_strictly_below_minimum(self):
        items = {}
        service.add_item(items, "below", 1, 2)
        service.add_item(items, "equal", 2, 2)
        self.assertEqual([i.name for i in service.low_stock(items)], ["below"])
