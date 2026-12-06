"""The Item record, its validation rules and the shared error type."""
from dataclasses import dataclass


class InventoryError(Exception):
    """An error whose message is meant to be shown to the user."""


@dataclass
class Item:
    name: str
    quantity: int
    min_stock: int = 0

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise InventoryError("item name must not be empty")
        for label, value in (("quantity", self.quantity), ("minimum stock", self.min_stock)):
            if type(value) is not int or value < 0:
                raise InventoryError(f"{label} must be a whole number, 0 or more")
        self.name = self.name.strip()

    @property
    def is_low(self):
        return self.quantity < self.min_stock
