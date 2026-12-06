"""Container for everything that is persisted."""
from dataclasses import dataclass, field

from todo.models.project import Project
from todo.models.task import Task


@dataclass
class Database:
    tasks: list[Task] = field(default_factory=list)
    projects: list[Project] = field(default_factory=lambda: [Project("inbox")])
    next_id: int = 1
