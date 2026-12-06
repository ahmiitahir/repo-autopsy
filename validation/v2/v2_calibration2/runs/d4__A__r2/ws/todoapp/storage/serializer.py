"""Convert models to and from JSON-friendly dicts."""
from datetime import date
from typing import Any, Dict

from todoapp.models.project import Project
from todoapp.models.recurrence import Recurrence
from todoapp.models.task import Task


def _d(value):
    return date.fromisoformat(value) if value else None


def task_to_dict(t: Task) -> Dict[str, Any]:
    return {
        "id": t.id, "title": t.title, "project": t.project, "tags": list(t.tags),
        "due": t.due.isoformat() if t.due else None,
        "recurrence": str(t.recurrence) if t.recurrence else None,
        "done": t.done,
        "created": t.created.isoformat() if t.created else None,
        "completed": t.completed.isoformat() if t.completed else None,
    }


def task_from_dict(d: Dict[str, Any]) -> Task:
    return Task(
        id=d["id"], title=d["title"], project=d.get("project", "inbox"),
        tags=list(d.get("tags", [])), due=_d(d.get("due")),
        recurrence=Recurrence.parse(d["recurrence"]) if d.get("recurrence") else None,
        done=bool(d.get("done", False)), created=_d(d.get("created")),
        completed=_d(d.get("completed")),
    )


def project_to_dict(p: Project) -> Dict[str, Any]:
    return {"name": p.name, "description": p.description}


def project_from_dict(d: Dict[str, Any]) -> Project:
    return Project(d["name"], d.get("description", ""))
