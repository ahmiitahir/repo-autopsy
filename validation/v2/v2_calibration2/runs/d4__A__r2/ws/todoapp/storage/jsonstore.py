"""JSON file persistence with atomic writes."""
import json
import os
import tempfile
from dataclasses import dataclass, field
from typing import Dict, List

from todoapp.models.project import Project
from todoapp.models.task import Task
from todoapp.storage.serializer import (project_from_dict, project_to_dict,
                                        task_from_dict, task_to_dict)


@dataclass
class Database:
    tasks: List[Task] = field(default_factory=list)
    projects: Dict[str, Project] = field(default_factory=dict)
    next_id: int = 1


class JsonStore:
    def __init__(self, path: str):
        self.path = path

    def load(self) -> Database:
        if not os.path.exists(self.path):
            return Database()
        with open(self.path, encoding="utf-8") as f:
            raw = json.load(f)
        projects = {p["name"]: project_from_dict(p) for p in raw.get("projects", [])}
        return Database([task_from_dict(t) for t in raw.get("tasks", [])],
                        projects, raw.get("next_id", 1))

    def save(self, db: Database) -> None:
        data = {"next_id": db.next_id,
                "projects": [project_to_dict(p) for p in db.projects.values()],
                "tasks": [task_to_dict(t) for t in db.tasks]}
        directory = os.path.dirname(os.path.abspath(self.path))
        fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp, self.path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise
