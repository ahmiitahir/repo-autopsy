import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from inventory.models import InventoryError, Item


def load(path):
    """Return {name: Item}. A missing file is an empty inventory."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        items = [Item(**record) for record in json.loads(text)]
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError, InventoryError) as exc:
        raise InventoryError(f"cannot read {path}: {exc}") from exc
    return {item.name: item for item in items}


def save(path, items):
    """Write to a temporary file, then rename, so a failure keeps the old data."""
    path = Path(path)
    records = [asdict(item) for item in items.values()]
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as handle:
            temp_name = handle.name
            json.dump(records, handle, indent=2)
        os.replace(temp_name, path)
    except OSError as exc:
        if temp_name and os.path.exists(temp_name):
            os.remove(temp_name)
        raise InventoryError(f"cannot write {path}: {exc}") from exc
