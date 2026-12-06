from dataclasses import dataclass


class InventoryError(Exception):
    """An error that can be shown to the user as-is."""


@dataclass(frozen=True)
class Item:
    name: str
    quantity: int
    min_stock: int = 0

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise InventoryError("name must be a non-empty string")
        for field in ("quantity", "min_stock"):
            value = getattr(self, field)
            if type(value) is not int or value < 0:
                raise InventoryError(f"{field} must be a non-negative integer")

    @property
    def is_low(self):
        return self.quantity < self.min_stock
