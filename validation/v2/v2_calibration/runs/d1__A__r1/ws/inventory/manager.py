"""Inventory operations on top of storage."""
from typing import List

from inventory.models import Item
from inventory import storage


class Inventory:
    def __init__(self, path: str):
        self.path = path
        self.items: List[Item] = storage.load_items(path)

    def add(self, name: str, quantity: int, min_stock: int = 0) -> Item:
        if quantity < 0 or min_stock < 0:
            raise ValueError("quantity and min_stock must be non-negative")
        for item in self.items:
            if item.name == name:
                item.quantity += quantity
                if min_stock:
                    item.min_stock = min_stock
                storage.save_items(self.path, self.items)
                return item
        item = Item(name, quantity, min_stock)
        self.items.append(item)
        storage.save_items(self.path, self.items)
        return item

    def remove(self, name: str) -> None:
        remaining = [i for i in self.items if i.name != name]
        if len(remaining) == len(self.items):
            raise KeyError(name)
        self.items = remaining
        storage.save_items(self.path, self.items)

    def list(self) -> List[Item]:
        return list(self.items)

    def low_stock(self) -> List[Item]:
        return [i for i in self.items if i.is_low()]
