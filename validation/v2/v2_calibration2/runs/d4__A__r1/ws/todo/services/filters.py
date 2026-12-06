"""Task filtering."""
from datetime import date

from todo.models.task import Task


def filter_tasks(tasks, project=None, tag=None, include_done=False,
                 overdue_on: date | None = None):
    out = []
    for t in tasks:
        if t.done and not include_done:
            continue
        if project and t.project != project:
            continue
        if tag and tag not in t.tags:
            continue
        if overdue_on and not t.is_overdue(overdue_on):
            continue
        out.append(t)
    return sorted(out, key=sort_key)


def sort_key(t: Task):
    return (t.due is None, t.due or date.max, t.id)
