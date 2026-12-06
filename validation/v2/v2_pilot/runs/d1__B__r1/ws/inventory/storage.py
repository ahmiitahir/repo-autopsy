"""Load and save items as a JSON file."""

import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from .models import InventoryError, Item


def load_items(path):
    """Return {name: Item}. A missing file is an empty inventory."""
    try:
        records = json.loads(Path(path).read_text(encoding="utf-8"))
        items = [Item(**record) for record in records]
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError, InventoryError) as error:
        raise InventoryError(f"cannot read {path}: {error}") from error
    by_name = {item.name: item for item in items}
    if len(by_name) != len(items):
        raise InventoryError(f"cannot read {path}: duplicate item names")
    return by_name


def save_items(path, items):
    """Write to a temporary file first so a failed save keeps the old data."""
    records = [asdict(item) for item in items.values()]
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=Path(path).parent, delete=False
        ) as handle:
            temp_name = handle.name
            json.dump(records, handle, indent=2)
        os.replace(temp_name, path)
    except OSError as error:
        if temp_name:
            Path(temp_name).unlink(missing_ok=True)
        raise InventoryError(f"cannot write {path}: {error}") from error
