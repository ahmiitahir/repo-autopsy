"""Convert model objects to/from plain JSON-compatible dicts."""
from datetime import date

from todo.models.database import Database
from todo.models.project import Project
from todo.models.recurrence import Recurrence
from todo.models.task import Task
from todo.utils.dates import parse_date


def _d(d: date | None):
    return d.isoformat() if d else None


def task_to_dict(t: Task) -> dict:
    return {
        "id": t.id, "title": t.title, "project": t.project, "tags": t.tags,
        "due": _d(t.due), "done": t.done, "completed_on": _d(t.completed_on),
        "recurrence": ({"interval": t.recurrence.interval, "unit": t.recurrence.unit}
                       if t.recurrence else None),
    }


def task_from_dict(d: dict) -> Task:
    r = d.get("recurrence")
    return Task(
        id=d["id"], title=d["title"], project=d.get("project", "inbox"),
        tags=list(d.get("tags", [])),
        due=parse_date(d["due"]) if d.get("due") else None,
        recurrence=Recurrence(r["interval"], r["unit"]) if r else None,
        done=d.get("done", False),
        completed_on=parse_date(d["completed_on"]) if d.get("completed_on") else None,
    )


def db_to_dict(db: Database) -> dict:
    return {
        "next_id": db.next_id,
        "projects": [{"name": p.name, "description": p.description} for p in db.projects],
        "tasks": [task_to_dict(t) for t in db.tasks],
    }


def db_from_dict(d: dict) -> Database:
    db = Database(
        tasks=[task_from_dict(t) for t in d.get("tasks", [])],
        projects=[Project(p["name"], p.get("description", "")) for p in d.get("projects", [])],
        next_id=d.get("next_id", 1),
    )
    if not any(p.name == "inbox" for p in db.projects):
        db.projects.insert(0, Project("inbox"))
    return db
