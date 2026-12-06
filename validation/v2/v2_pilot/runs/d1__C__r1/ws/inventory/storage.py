"""Load and save items in a JSON file."""
import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from inventory.models import InventoryError, Item


def load(path):
    """Return {name: Item}. A missing file is an empty inventory."""
    try:
        records = json.loads(Path(path).read_text(encoding="utf-8"))
        items = [Item(**record) for record in records]
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError, InventoryError) as error:
        raise InventoryError(f"cannot read {path}: {error}") from error
    return {item.name: item for item in items}


def save(path, items):
    """Write to a temporary file, then rename, so a failed write keeps the old data."""
    target = Path(path)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=target.parent, delete=False
        ) as handle:
            temp_name = handle.name
            json.dump([asdict(item) for item in items.values()], handle, indent=2)
        os.replace(temp_name, target)
    except OSError as error:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)
        raise InventoryError(f"cannot write {path}: {error}") from error
