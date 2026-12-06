"""argparse definition for the CLI."""
import argparse


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="todo", description="Command-line todo manager")
    p.add_argument("--file", default=None, help="JSON data file (default: ~/.todo.json or $TODO_FILE)")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add", help="add a task")
    a.add_argument("title")
    a.add_argument("-p", "--project", default="inbox")
    a.add_argument("-t", "--tag", action="append", default=[], help="repeatable")
    a.add_argument("-d", "--due", help="YYYY-MM-DD, today, tomorrow, +3d, +2w")
    a.add_argument("-r", "--repeat", help="daily, weekly, monthly, 3d, 2w, 1m")

    l = sub.add_parser("list", help="list tasks")
    l.add_argument("-p", "--project")
    l.add_argument("-t", "--tag")
    l.add_argument("--status", choices=["open", "done", "all"], default="open")
    l.add_argument("--overdue", action="store_true")
    l.add_argument("--due-before")

    for name, h in (("done", "complete a task"), ("rm", "delete a task")):
        c = sub.add_parser(name, help=h)
        c.add_argument("id", type=int)

    pr = sub.add_parser("project", help="create a project")
    pr.add_argument("name")
    pr.add_argument("--description", default="")

    r = sub.add_parser("report", help="show summary report")
    r.add_argument("--json", action="store_true", help="output JSON")
    return p
