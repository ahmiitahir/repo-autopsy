"""Task model."""
from dataclasses import dataclass, field
from datetime import date

from todo.models.recurrence import Recurrence


@dataclass
class Task:
    id: int
    title: str
    project: str = "inbox"
    tags: list[str] = field(default_factory=list)
    due: date | None = None
    recurrence: Recurrence | None = None
    done: bool = False
    completed_on: date | None = None

    def is_overdue(self, today: date) -> bool:
        return not self.done and self.due is not None and self.due < today
