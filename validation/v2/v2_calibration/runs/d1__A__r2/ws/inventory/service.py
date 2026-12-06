"""Inventory operations on an in-memory dict of items."""
from inventory.models import Item


def add_item(items, name, quantity, min_stock=0):
    if quantity < 0 or min_stock < 0:
        raise ValueError("quantity and min_stock must be non-negative")
    if name in items:
        items[name].quantity += quantity
        if min_stock:
            items[name].min_stock = min_stock
    else:
        items[name] = Item(name, quantity, min_stock)
    return items[name]


def remove_item(items, name):
    if name not in items:
        raise KeyError(f"no such item: {name}")
    return items.pop(name)


def list_items(items):
    return sorted(items.values(), key=lambda i: i.name)


def low_stock(items):
    return [i for i in list_items(items) if i.is_low()]
