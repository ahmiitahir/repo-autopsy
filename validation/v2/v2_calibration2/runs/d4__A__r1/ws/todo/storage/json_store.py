"""Load/save the Database as a JSON file (atomic write)."""
import json
import os
from pathlib import Path

from todo.models.database import Database
from todo.storage.serializer import db_from_dict, db_to_dict


class JsonStore:
    def __init__(self, path: str | os.PathLike):
        self.path = Path(path)

    def load(self) -> Database:
        if not self.path.exists():
            return Database()
        with self.path.open(encoding="utf-8") as f:
            return db_from_dict(json.load(f))

    def save(self, db: Database) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(db_to_dict(db), f, indent=2)
        os.replace(tmp, self.path)
