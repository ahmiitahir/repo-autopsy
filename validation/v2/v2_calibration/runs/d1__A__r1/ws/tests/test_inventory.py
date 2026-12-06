import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from inventory.manager import Inventory
from inventory.cli import main


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "inv.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_add_and_persist(self):
        Inventory(self.path).add("bolt", 5, 10)
        items = Inventory(self.path).list()
        self.assertEqual([(i.name, i.quantity) for i in items], [("bolt", 5)])

    def test_add_existing_accumulates(self):
        inv = Inventory(self.path)
        inv.add("nut", 2)
        inv.add("nut", 3)
        self.assertEqual(inv.list()[0].quantity, 5)

    def test_remove(self):
        inv = Inventory(self.path)
        inv.add("nut", 2)
        inv.remove("nut")
        self.assertEqual(inv.list(), [])
        with self.assertRaises(KeyError):
            inv.remove("nut")

    def test_low_stock(self):
        inv = Inventory(self.path)
        inv.add("a", 1, 5)
        inv.add("b", 9, 5)
        self.assertEqual([i.name for i in inv.low_stock()], ["a"])

    def test_cli(self):
        self.assertEqual(main(["--file", self.path, "add", "x", "1", "--min-stock", "2"]), 0)
        self.assertEqual(main(["--file", self.path, "low"]), 0)
        self.assertEqual(main(["--file", self.path, "remove", "nope"]), 1)


if __name__ == "__main__":
    unittest.main()
