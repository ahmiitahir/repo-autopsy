"""Build summary data for the report command."""
from collections import Counter
from datetime import date
from typing import Dict, Iterable

from todoapp.models.task import Task


def build_report(tasks: Iterable[Task], today: date) -> Dict:
    tasks = list(tasks)
    open_t = [t for t in tasks if not t.done]
    projects: Dict[str, Dict[str, int]] = {}
    for t in tasks:
        p = projects.setdefault(t.project, {"open": 0, "done": 0, "overdue": 0})
        p["done" if t.done else "open"] += 1
        if t.is_overdue(today):
            p["overdue"] += 1
    tags = Counter(tag for t in open_t for tag in t.tags)
    return {
        "total": len(tasks),
        "open": len(open_t),
        "done": len(tasks) - len(open_t),
        "overdue": sum(t.is_overdue(today) for t in tasks),
        "due_today": sum(1 for t in open_t if t.due == today),
        "recurring": sum(1 for t in open_t if t.recurrence),
        "projects": dict(sorted(projects.items())),
        "tags": dict(sorted(tags.items(), key=lambda kv: (-kv[1], kv[0]))),
    }
