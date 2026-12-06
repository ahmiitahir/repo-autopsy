"""Business logic for tasks and projects."""
from datetime import date
from typing import List, Optional, Tuple

from todoapp.models.project import Project
from todoapp.models.recurrence import Recurrence
from todoapp.models.task import Task
from todoapp.services.filters import filter_tasks
from todoapp.services.recurring import next_occurrence
from todoapp.storage.jsonstore import Database, JsonStore


class TaskService:
    def __init__(self, store: JsonStore):
        self.store = store
        self.db: Database = store.load()

    def _get(self, task_id: int) -> Task:
        for t in self.db.tasks:
            if t.id == task_id:
                return t
        raise KeyError(f"no task with id {task_id}")

    def add_project(self, name: str, description: str = "") -> Project:
        p = Project(name, description)
        if p.name in self.db.projects:
            raise ValueError(f"project {p.name!r} already exists")
        self.db.projects[p.name] = p
        self.store.save(self.db)
        return p

    def add_task(self, title: str, today: date, project: str = "inbox",
                 tags: Optional[List[str]] = None, due: Optional[date] = None,
                 recurrence: Optional[str] = None) -> Task:
        if not title.strip():
            raise ValueError("title must not be empty")
        rec = Recurrence.parse(recurrence) if recurrence else None
        if rec and due is None:
            raise ValueError("recurring tasks need a due date")
        pname = Project(project).name
        self.db.projects.setdefault(pname, Project(pname))
        task = Task(self.db.next_id, title.strip(), pname,
                    sorted({t.strip().lower() for t in (tags or []) if t.strip()}),
                    due, rec, created=today)
        self.db.next_id += 1
        self.db.tasks.append(task)
        self.store.save(self.db)
        return task

    def complete(self, task_id: int, today: date) -> Tuple[Task, Optional[Task]]:
        task = self._get(task_id)
        if task.done:
            raise ValueError(f"task {task_id} is already done")
        task.done, task.completed = True, today
        nxt = next_occurrence(task, self.db.next_id, today)
        if nxt:
            self.db.next_id += 1
            self.db.tasks.append(nxt)
        self.store.save(self.db)
        return task, nxt

    def delete(self, task_id: int) -> None:
        self.db.tasks.remove(self._get(task_id))
        self.store.save(self.db)

    def list_tasks(self, today: date, **criteria) -> List[Task]:
        return filter_tasks(self.db.tasks, today, **criteria)
