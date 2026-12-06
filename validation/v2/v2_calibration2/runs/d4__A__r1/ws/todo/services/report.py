"""Summary report generation."""
from collections import Counter
from datetime import date, timedelta

from todo.models.database import Database
from todo.services.filters import filter_tasks


def build_report(db: Database, today: date) -> dict:
    open_tasks = filter_tasks(db.tasks)
    week = today + timedelta(days=7)
    by_project = Counter(t.project for t in open_tasks)
    by_tag = Counter(tag for t in open_tasks for tag in t.tags)
    return {
        "total": len(db.tasks),
        "open": len(open_tasks),
        "done": len(db.tasks) - len(open_tasks),
        "overdue": [t for t in open_tasks if t.is_overdue(today)],
        "due_this_week": [t for t in open_tasks if t.due and today <= t.due <= week],
        "by_project": dict(sorted(by_project.items())),
        "by_tag": dict(sorted(by_tag.items())),
    }
