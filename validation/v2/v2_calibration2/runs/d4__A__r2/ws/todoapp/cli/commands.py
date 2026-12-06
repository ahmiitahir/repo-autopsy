"""Command handlers and the main entry point."""
import json
import os
import sys
from typing import List, Optional

from todoapp.cli.parser import build_parser
from todoapp.reports.formatting import render_report, render_tasks
from todoapp.reports.report import build_report
from todoapp.services.task_service import TaskService
from todoapp.storage.jsonstore import JsonStore
from todoapp.utils.dates import parse_date, today as get_today


def run(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    path = args.file or os.environ.get("TODO_FILE") or os.path.expanduser("~/.todo.json")
    today = get_today()
    try:
        svc = TaskService(JsonStore(path))
        if args.command == "add":
            due = parse_date(args.due, today) if args.due else None
            t = svc.add_task(args.title, today, args.project, args.tag, due, args.repeat)
            print(f"Added task {t.id}")
        elif args.command == "list":
            before = parse_date(args.due_before, today) if args.due_before else None
            tasks = svc.list_tasks(today, project=args.project, tag=args.tag,
                                   status=args.status, overdue=args.overdue, due_before=before)
            print(render_tasks(tasks, today))
        elif args.command == "done":
            t, nxt = svc.complete(args.id, today)
            print(f"Completed task {t.id}")
            if nxt:
                print(f"Next occurrence: task {nxt.id} due {nxt.due}")
        elif args.command == "rm":
            svc.delete(args.id)
            print(f"Deleted task {args.id}")
        elif args.command == "project":
            p = svc.add_project(args.name, args.description)
            print(f"Created project {p.name}")
        elif args.command == "report":
            rep = build_report(svc.db.tasks, today)
            print(json.dumps(rep, indent=2) if args.json else render_report(rep))
    except (ValueError, KeyError) as e:
        print(f"error: {e.args[0] if e.args else e}", file=sys.stderr)
        return 1
    return 0
