"""The Task model."""
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional

from todoapp.models.recurrence import Recurrence


@dataclass
class Task:
    id: int
    title: str
    project: str = "inbox"
    tags: List[str] = field(default_factory=list)
    due: Optional[date] = None
    recurrence: Optional[Recurrence] = None
    done: bool = False
    created: Optional[date] = None
    completed: Optional[date] = None

    def is_overdue(self, today: date) -> bool:
        return not self.done and self.due is not None and self.due < today
