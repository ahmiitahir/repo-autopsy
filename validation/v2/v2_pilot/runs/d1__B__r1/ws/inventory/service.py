"""Inventory operations on an in-memory {name: Item} dictionary."""

from .models import InventoryError, Item


def add_item(items, name, quantity, min_stock=0):
    item = Item(name.strip(), quantity, min_stock)
    if item.name in items:
        raise InventoryError(f"item already exists: {item.name}")
    items[item.name] = item
    return item


def remove_item(items, name):
    try:
        return items.pop(name.strip())
    except KeyError:
        raise InventoryError(f"no such item: {name.strip()}") from None


def list_items(items):
    return sorted(items.values(), key=lambda item: item.name.lower())


def low_stock(items):
    return [item for item in list_items(items) if item.is_low]
