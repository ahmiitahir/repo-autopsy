from inventory.models import InventoryError, Item
from inventory.storage import load, save


def add_item(path, name, quantity, min_stock=0):
    item = Item(name.strip(), quantity, min_stock)
    items = load(path)
    if item.name in items:
        raise InventoryError(f"item already exists: {item.name}")
    items[item.name] = item
    save(path, items)
    return item


def remove_item(path, name):
    name = name.strip()
    items = load(path)
    if name not in items:
        raise InventoryError(f"no such item: {name}")
    item = items.pop(name)
    save(path, items)
    return item


def list_items(path):
    return sorted(load(path).values(), key=lambda item: item.name.lower())


def low_stock(path):
    return [item for item in list_items(path) if item.is_low]
