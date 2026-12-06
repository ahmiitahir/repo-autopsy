"""Creating the next occurrence of a recurring task."""
from datetime import date
from typing import Optional

from todoapp.models.task import Task


def next_occurrence(task: Task, new_id: int, today: date) -> Optional[Task]:
    """Return a fresh task for the next occurrence, or None if not recurring."""
    if task.recurrence is None:
        return None
    base = task.due or today
    nxt = task.recurrence.next_date(base)
    while nxt <= today and task.due is not None:  # skip occurrences already past
        nxt = task.recurrence.next_date(nxt)
    return Task(id=new_id, title=task.title, project=task.project, tags=list(task.tags),
                due=nxt, recurrence=task.recurrence, created=today)
