"""Command handlers. Each takes (service, args, today) and returns output text."""
from todo.cli.formatting import format_report, format_task
from todo.models.recurrence import Recurrence
from todo.services.filters import filter_tasks
from todo.services.report import build_report
from todo.services.task_service import TaskService
from todo.utils.dates import parse_date


def cmd_add(svc: TaskService, args, today) -> str:
    due = parse_date(args.due, today) if args.due else None
    rec = Recurrence.parse(args.repeat) if args.repeat else None
    t = svc.add_task(args.title, args.project, args.tag, due, rec)
    return "added: " + format_task(t, today)


def cmd_list(svc, args, today) -> str:
    tasks = filter_tasks(svc.db.tasks, args.project, args.tag, args.all,
                         today if args.overdue else None)
    return "\n".join(format_task(t, today) for t in tasks) or "no tasks"


def cmd_done(svc, args, today) -> str:
    nxt = svc.complete(args.id, today)
    msg = f"completed {args.id}"
    return msg + (f"; next: {format_task(nxt, today)}" if nxt else "")


def cmd_rm(svc, args, today) -> str:
    svc.remove(args.id)
    return f"removed {args.id}"


def cmd_project(svc, args, today) -> str:
    if args.project_command == "add":
        svc.add_project(args.name, args.description)
        return f"added project {args.name}"
    return "\n".join(f"{p.name}  {p.description}".rstrip() for p in svc.db.projects)


def cmd_report(svc, args, today) -> str:
    return format_report(build_report(svc.db, today), today)


HANDLERS = {"add": cmd_add, "list": cmd_list, "done": cmd_done, "rm": cmd_rm,
            "project": cmd_project, "report": cmd_report}
