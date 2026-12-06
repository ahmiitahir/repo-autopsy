"""Parse command-line arguments, run one command and print the result."""

import argparse
import sys

from . import service
from .models import InventoryError
from .storage import load_items, save_items


def build_parser():
    parser = argparse.ArgumentParser(prog="inventory", description="Manage stock.")
    parser.add_argument(
        "--file", default="inventory.json", help="data file (default: %(default)s)"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a new item")
    add.add_argument("name")
    add.add_argument("quantity", type=int)
    add.add_argument("--min", type=int, default=0, dest="min_stock",
                     help="minimum stock level (default: 0)")
    add.set_defaults(run=run_add)

    remove = commands.add_parser("remove", help="remove an item")
    remove.add_argument("name")
    remove.set_defaults(run=run_remove)

    commands.add_parser("list", help="list all items").set_defaults(run=run_list)
    commands.add_parser(
        "low", help="list items below minimum stock"
    ).set_defaults(run=run_low)
    return parser


def run_add(args, items):
    item = service.add_item(items, args.name, args.quantity, args.min_stock)
    save_items(args.file, items)
    print(f"Added {item.name}")


def run_remove(args, items):
    item = service.remove_item(items, args.name)
    save_items(args.file, items)
    print(f"Removed {item.name}")


def run_list(args, items):
    print_items(service.list_items(items), "Inventory is empty.")


def run_low(args, items):
    print_items(service.low_stock(items), "No items below minimum stock.")


def print_items(items, empty_message):
    if not items:
        print(empty_message)
    for item in items:
        print(f"{item.name}: quantity {item.quantity}, minimum {item.min_stock}")


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.run(args, load_items(args.file))
    except InventoryError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0
