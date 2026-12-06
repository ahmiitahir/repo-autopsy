"""The inventory item and the errors shared by the other modules."""

from dataclasses import dataclass


class InventoryError(Exception):
    """A problem that should be shown to the user as a message."""


@dataclass(frozen=True)
class Item:
    name: str
    quantity: int
    min_stock: int = 0

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise InventoryError("item name must be non-empty text")
        for field in ("quantity", "min_stock"):
            value = getattr(self, field)
            if type(value) is not int or value < 0:
                raise InventoryError(f"{field} must be a whole number, 0 or more")

    @property
    def is_low(self):
        return self.quantity < self.min_stock
