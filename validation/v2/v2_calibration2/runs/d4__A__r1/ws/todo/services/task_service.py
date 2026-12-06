"""Business operations on the Database."""
from datetime import date

from todo.models.database import Database
from todo.models.project import Project
from todo.models.recurrence import Recurrence
from todo.models.task import Task


class TaskService:
    def __init__(self, db: Database):
        self.db = db

    def add_project(self, name: str, description: str = "") -> Project:
        if any(p.name == name for p in self.db.projects):
            raise ValueError(f"project exists: {name}")
        p = Project(name, description)
        self.db.projects.append(p)
        return p

    def add_task(self, title: str, project: str = "inbox", tags=(), due: date | None = None,
                 recurrence: Recurrence | None = None) -> Task:
        if not any(p.name == project for p in self.db.projects):
            raise ValueError(f"unknown project: {project}")
        if recurrence and not due:
            raise ValueError("recurring tasks need a due date")
        t = Task(self.db.next_id, title, project, sorted(set(tags)), due, recurrence)
        self.db.next_id += 1
        self.db.tasks.append(t)
        return t

    def get(self, task_id: int) -> Task:
        for t in self.db.tasks:
            if t.id == task_id:
                return t
        raise KeyError(f"no such task: {task_id}")

    def complete(self, task_id: int, today: date) -> Task | None:
        """Mark done. For recurring tasks returns the newly spawned next occurrence."""
        t = self.get(task_id)
        if t.done:
            raise ValueError(f"task {task_id} already done")
        t.done, t.completed_on = True, today
        if t.recurrence and t.due:
            nxt = t.recurrence.next_after(t.due)
            while nxt < today:  # skip missed occurrences
                nxt = t.recurrence.next_after(nxt)
            return self.add_task(t.title, t.project, t.tags, nxt, t.recurrence)
        return None

    def remove(self, task_id: int) -> None:
        self.db.tasks.remove(self.get(task_id))
