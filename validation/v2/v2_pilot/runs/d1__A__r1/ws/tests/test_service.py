import tempfile
import unittest
from pathlib import Path

from inventory.models import InventoryError
from inventory.service import add_item, list_items, low_stock, remove_item


class ServiceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "data.json"

    def test_add_list_remove(self):
        add_item(self.path, "nut", 5)
        add_item(self.path, "Bolt", 2)
        self.assertEqual([i.name for i in list_items(self.path)], ["Bolt", "nut"])
        remove_item(self.path, "nut")
        self.assertEqual([i.name for i in list_items(self.path)], ["Bolt"])

    def test_low_stock_is_strictly_below_minimum(self):
        add_item(self.path, "below", 1, 2)
        add_item(self.path, "equal", 2, 2)
        self.assertEqual([i.name for i in low_stock(self.path)], ["below"])

    def test_rejects_bad_requests(self):
        add_item(self.path, "nut", 5)
        for call in (
            lambda: add_item(self.path, "nut", 1),
            lambda: add_item(self.path, "x", -1),
            lambda: add_item(self.path, "  ", 1),
            lambda: remove_item(self.path, "missing"),
        ):
            with self.assertRaises(InventoryError):
                call()

    def test_corrupt_file_is_not_overwritten(self):
        self.path.write_text("not json", encoding="utf-8")
        with self.assertRaises(InventoryError):
            add_item(self.path, "nut", 1)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "not json")


if __name__ == "__main__":
    unittest.main()
