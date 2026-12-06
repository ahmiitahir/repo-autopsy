"""Data model for inventory items."""
from dataclasses import dataclass, asdict


@dataclass
class Item:
    name: str
    quantity: int
    min_stock: int = 0

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(d["name"], int(d["quantity"]), int(d.get("min_stock", 0)))

    def is_low(self):
        return self.quantity < self.min_stock
