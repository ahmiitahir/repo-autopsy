"""Command-line interface."""
import argparse
import sys

from inventory.manager import Inventory


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="inventory")
    p.add_argument("--file", default="inventory.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("name")
    a.add_argument("quantity", type=int)
    a.add_argument("--min-stock", type=int, default=0)
    r = sub.add_parser("remove")
    r.add_argument("name")
    sub.add_parser("list")
    sub.add_parser("low")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    inv = Inventory(args.file)
    try:
        if args.cmd == "add":
            i = inv.add(args.name, args.quantity, args.min_stock)
            print(f"{i.name}: {i.quantity} (min {i.min_stock})")
        elif args.cmd == "remove":
            inv.remove(args.name)
            print(f"removed {args.name}")
        else:
            items = inv.list() if args.cmd == "list" else inv.low_stock()
            for i in items:
                print(f"{i.name}\t{i.quantity}\t(min {i.min_stock})")
    except (KeyError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0
