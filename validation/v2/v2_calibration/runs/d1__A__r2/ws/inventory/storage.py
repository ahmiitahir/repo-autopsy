"""Load and save items to a JSON file."""
import json
import os

from inventory.models import Item


def load(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {d["name"]: Item.from_dict(d) for d in json.load(f)}


def save(path, items):
    with open(path, "w", encoding="utf-8") as f:
        json.dump([i.to_dict() for i in items.values()], f, indent=2)
