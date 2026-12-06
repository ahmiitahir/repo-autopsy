"""Item data model."""
from dataclasses import dataclass, asdict


@dataclass
class Item:
    name: str
    quantity: int
    min_stock: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Item":
        return cls(d["name"], int(d["quantity"]), int(d.get("min_stock", 0)))

    def is_low(self) -> bool:
        return self.quantity < self.min_stock
