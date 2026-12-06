"""Entry point wiring parser, storage, service and handlers."""
import os
import sys
from datetime import date

from todo.cli.commands import HANDLERS
from todo.cli.parser import build_parser
from todo.services.task_service import TaskService
from todo.storage.json_store import JsonStore


def main(argv=None, today: date | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = args.file or os.environ.get("TODO_FILE") or os.path.expanduser("~/.todo.json")
    store = JsonStore(path)
    svc = TaskService(store.load())
    try:
        out = HANDLERS[args.command](svc, args, today or date.today())
    except (ValueError, KeyError) as e:
        print(f"error: {e.args[0] if e.args else e}", file=sys.stderr)
        return 1
    store.save(svc.db)
    print(out)
    return 0
