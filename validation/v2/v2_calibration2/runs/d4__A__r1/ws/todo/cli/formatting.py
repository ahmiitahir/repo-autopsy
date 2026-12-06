"""Text rendering for tasks and reports."""
from datetime import date

from todo.models.task import Task


def format_task(t: Task, today: date) -> str:
    box = "[x]" if t.done else "[ ]"
    parts = [f"{t.id:>3} {box} {t.title}", f"({t.project})"]
    if t.tags:
        parts.append(" ".join("#" + g for g in t.tags))
    if t.due:
        parts.append(f"due {t.due}" + (" OVERDUE" if t.is_overdue(today) else ""))
    if t.recurrence:
        parts.append(f"repeats {t.recurrence}")
    return "  ".join(parts)


def format_report(r: dict, today: date) -> str:
    lines = [f"Report for {today}", "=" * 24,
             f"Total: {r['total']}  Open: {r['open']}  Done: {r['done']}", ""]
    for title, key in (("Overdue", "overdue"), ("Due in next 7 days", "due_this_week")):
        lines.append(f"{title} ({len(r[key])}):")
        lines += [f"  {format_task(t, today)}" for t in r[key]] or ["  none"]
        lines.append("")
    for title, key in (("Open by project", "by_project"), ("Open by tag", "by_tag")):
        lines.append(f"{title}:")
        lines += [f"  {k}: {v}" for k, v in r[key].items()] or ["  none"]
    return "\n".join(lines)
