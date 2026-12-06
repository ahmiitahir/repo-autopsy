import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from inventory import service, storage
from inventory.cli import main


class ServiceTests(unittest.TestCase):
    def test_add_remove(self):
        items = {}
        service.add_item(items, "bolt", 5, 10)
        service.add_item(items, "bolt", 2)
        self.assertEqual(items["bolt"].quantity, 7)
        service.remove_item(items, "bolt")
        self.assertEqual(items, {})
        with self.assertRaises(KeyError):
            service.remove_item(items, "bolt")

    def test_low_stock(self):
        items = {}
        service.add_item(items, "a", 1, 5)
        service.add_item(items, "b", 9, 5)
        self.assertEqual([i.name for i in service.low_stock(items)], ["a"])


class CliStorageTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "inv.json")
            self.assertEqual(main(["--file", f, "add", "nut", "3", "--min", "4"]), 0)
            self.assertEqual(storage.load(f)["nut"].min_stock, 4)
            self.assertEqual(main(["--file", f, "remove", "nut"]), 0)
            self.assertEqual(main(["--file", f, "remove", "nut"]), 1)


if __name__ == "__main__":
    unittest.main()
