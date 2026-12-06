import tempfile
import unittest
from pathlib import Path

from inventory.models import InventoryError, Item
from inventory.storage import load_items, save_items


class StorageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "data.json"

    def test_missing_file_is_empty(self):
        self.assertEqual(load_items(self.path), {})

    def test_round_trip(self):
        items = {"nut": Item("nut", 3, 5)}
        save_items(self.path, items)
        self.assertEqual(load_items(self.path), items)

    def test_bad_data_is_reported(self):
        record = '{"name": "a", "quantity": 1}'
        for text in ("{oops", "5", '[{"name": 1, "quantity": 1}]',
                     f"[{record}, {record}]"):
            self.path.write_text(text, encoding="utf-8")
            with self.assertRaises(InventoryError):
                load_items(self.path)
