"""Task filtering."""
from datetime import date
from typing import Iterable, List, Optional

from todoapp.models.task import Task


def filter_tasks(tasks: Iterable[Task], today: date, project: Optional[str] = None,
                 tag: Optional[str] = None, status: str = "open",
                 overdue: bool = False, due_before: Optional[date] = None) -> List[Task]:
    out = []
    for t in tasks:
        if status == "open" and t.done:
            continue
        if status == "done" and not t.done:
            continue
        if project and t.project != project.lower():
            continue
        if tag and tag.lower() not in t.tags:
            continue
        if overdue and not t.is_overdue(today):
            continue
        if due_before and (t.due is None or t.due > due_before):
            continue
        out.append(t)
    return sorted(out, key=lambda t: (t.due is None, t.due or date.max, t.id))
