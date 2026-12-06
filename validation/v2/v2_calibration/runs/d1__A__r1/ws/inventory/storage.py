"""JSON file persistence."""
import json
import os
from typing import List

from inventory.models import Item


def load_items(path: str) -> List[Item]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [Item.from_dict(d) for d in json.load(f)]


def save_items(path: str, items: List[Item]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump([i.to_dict() for i in items], f, indent=2)
