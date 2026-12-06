import unittest

from inventory import service
from inventory.models import InventoryError


class ServiceTests(unittest.TestCase):
    def test_add_accumulates_and_keeps_minimum(self):
        items = {}
        service.add_item(items, "bolt", 2, 5)
        item = service.add_item(items, " bolt ", 1)
        self.assertEqual((item.quantity, item.min_stock), (3, 5))

    def test_remove_and_missing_item(self):
        items = {}
        service.add_item(items, "nut", 1)
        service.remove_item(items, "nut")
        self.assertEqual(items, {})
        with self.assertRaises(InventoryError):
            service.remove_item(items, "nut")

    def test_low_stock_is_strictly_below(self):
        items = {}
        service.add_item(items, "low", 1, 2)
        service.add_item(items, "equal", 2, 2)
        self.assertEqual([i.name for i in service.low_stock(items)], ["low"])

    def test_invalid_values_rejected(self):
        for name, quantity, minimum in (("", 1, 0), ("a", -1, 0), ("a", 1, -1)):
            with self.assertRaises(InventoryError):
                service.add_item({}, name, quantity, minimum)


if __name__ == "__main__":
    unittest.main()
