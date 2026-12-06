"""Plain-text rendering of tasks and reports."""
from datetime import date
from typing import Dict, Iterable

from todoapp.models.task import Task


def render_tasks(tasks: Iterable[Task], today: date) -> str:
    rows = []
    for t in tasks:
        flag = "x" if t.done else ("!" if t.is_overdue(today) else " ")
        due = t.due.isoformat() if t.due else "-"
        extra = " ".join(["#" + g for g in t.tags] + (["(every %s)" % t.recurrence] if t.recurrence else []))
        rows.append(f"[{flag}] {t.id:>3}  {due:<10}  {t.project:<10}  {t.title}  {extra}".rstrip())
    return "\n".join(rows) if rows else "No tasks."


def render_report(r: Dict) -> str:
    lines = ["Todo report", "===========",
             f"Total: {r['total']}  Open: {r['open']}  Done: {r['done']}",
             f"Overdue: {r['overdue']}  Due today: {r['due_today']}  Recurring: {r['recurring']}",
             "", "By project:"]
    for name, c in r["projects"].items():
        lines.append(f"  {name:<12} open={c['open']} done={c['done']} overdue={c['overdue']}")
    lines += ["", "Open tasks by tag:"]
    lines += [f"  #{k:<12} {v}" for k, v in r["tags"].items()] or ["  (none)"]
    return "\n".join(lines)
