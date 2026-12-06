import argparse
import sys

from inventory.formatting import format_table
from inventory.models import InventoryError
from inventory.service import add_item, list_items, low_stock, remove_item


def build_parser():
    parser = argparse.ArgumentParser(prog="inventory", description="Manage an inventory.")
    parser.add_argument(
        "--file", default="inventory.json", help="data file (default: %(default)s)"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a new item")
    add.add_argument("name")
    add.add_argument("quantity", type=int)
    add.add_argument("--min", type=int, default=0, dest="min_stock", help="minimum stock")

    remove = commands.add_parser("remove", help="remove an item")
    remove.add_argument("name")

    commands.add_parser("list", help="list all items")
    commands.add_parser("low", help="report items below their minimum stock")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "add":
            item = add_item(args.file, args.name, args.quantity, args.min_stock)
            print(f"Added {item.name}")
        elif args.command == "remove":
            print(f"Removed {remove_item(args.file, args.name).name}")
        elif args.command == "list":
            items = list_items(args.file)
            print(format_table(items) if items else "Inventory is empty.")
        else:
            items = low_stock(args.file)
            print(format_table(items) if items else "No items are below minimum stock.")
    except InventoryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
