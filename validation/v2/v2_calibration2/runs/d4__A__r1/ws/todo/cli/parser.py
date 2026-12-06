"""argparse definition."""
import argparse


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="todo", description="Command-line todo manager")
    p.add_argument("--file", default=None, help="JSON data file (default ~/.todo.json or $TODO_FILE)")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add", help="add a task")
    a.add_argument("title")
    a.add_argument("-p", "--project", default="inbox")
    a.add_argument("-t", "--tag", action="append", default=[])
    a.add_argument("-d", "--due", help="YYYY-MM-DD, today, tomorrow, +Nd")
    a.add_argument("-r", "--repeat", help="daily, weekly, monthly, 3d, 2w, 1m")

    l = sub.add_parser("list", help="list tasks")
    l.add_argument("-p", "--project")
    l.add_argument("-t", "--tag")
    l.add_argument("--all", action="store_true", help="include completed")
    l.add_argument("--overdue", action="store_true")

    for name, h in (("done", "complete a task"), ("rm", "delete a task")):
        c = sub.add_parser(name, help=h)
        c.add_argument("id", type=int)

    pr = sub.add_parser("project", help="manage projects")
    ps = pr.add_subparsers(dest="project_command", required=True)
    pa = ps.add_parser("add")
    pa.add_argument("name")
    pa.add_argument("--description", default="")
    ps.add_parser("list")

    sub.add_parser("report", help="summary report")
    return p
