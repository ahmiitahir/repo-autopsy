"""Inventory operations on an in-memory {name: Item} dict."""
from inventory.models import InventoryError, Item


def add_item(items, name, quantity, min_stock=None):
    """Add a new item, or add stock to an existing one.

    min_stock=None keeps the existing minimum (0 for a new item).
    """
    new = Item(name, quantity, 0 if min_stock is None else min_stock)
    old = items.get(new.name)
    if old:
        new = Item(
            new.name,
            old.quantity + new.quantity,
            old.min_stock if min_stock is None else min_stock,
        )
    items[new.name] = new
    return new


def remove_item(items, name):
    """Delete an item entirely."""
    try:
        return items.pop(name.strip())
    except KeyError:
        raise InventoryError(f"no such item: {name}") from None


def list_items(items):
    return sorted(items.values(), key=lambda item: item.name.lower())


def low_stock(items):
    """Items whose quantity is strictly below their minimum."""
    return [item for item in list_items(items) if item.is_low]
