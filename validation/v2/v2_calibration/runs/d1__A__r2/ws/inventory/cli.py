"""Command-line interface."""
import argparse
import sys

from inventory import service, storage

DEFAULT_FILE = "inventory.json"


def build_parser():
    p = argparse.ArgumentParser(prog="inventory")
    p.add_argument("--file", default=DEFAULT_FILE, help="JSON data file")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="add an item (or increase its quantity)")
    a.add_argument("name")
    a.add_argument("quantity", type=int)
    a.add_argument("--min", type=int, default=0, dest="min_stock")
    r = sub.add_parser("remove", help="remove an item")
    r.add_argument("name")
    sub.add_parser("list", help="list all items")
    sub.add_parser("low", help="report items below minimum stock")
    return p


def _print(items):
    if not items:
        print("(none)")
    for i in items:
        print(f"{i.name}: {i.quantity} (min {i.min_stock})")


def main(argv=None):
    args = build_parser().parse_args(argv)
    items = storage.load(args.file)
    try:
        if args.cmd == "add":
            service.add_item(items, args.name, args.quantity, args.min_stock)
            storage.save(args.file, items)
        elif args.cmd == "remove":
            service.remove_item(items, args.name)
            storage.save(args.file, items)
        elif args.cmd == "list":
            _print(service.list_items(items))
        elif args.cmd == "low":
            _print(service.low_stock(items))
    except (KeyError, ValueError) as e:
        print(f"error: {e.args[0]}", file=sys.stderr)
        return 1
    return 0
