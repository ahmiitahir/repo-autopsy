"""Argument parsing, command handlers and output."""
import argparse
import sys

from inventory import service, storage
from inventory.models import InventoryError


def _print_items(found, empty_message):
    if not found:
        print(empty_message)
        return
    for item in found:
        print(f"{item.name}\tquantity={item.quantity}\tmin={item.min_stock}")


def _add(items, args):
    item = service.add_item(items, args.name, args.quantity, args.min_stock)
    storage.save(args.file, items)
    print(f"{item.name}: quantity is now {item.quantity}")


def _remove(items, args):
    item = service.remove_item(items, args.name)
    storage.save(args.file, items)
    print(f"removed {item.name}")


def _list(items, args):
    _print_items(service.list_items(items), "inventory is empty")


def _low(items, args):
    _print_items(service.low_stock(items), "no items below minimum stock")


def build_parser():
    parser = argparse.ArgumentParser(prog="inventory", description="Manage an inventory.")
    parser.add_argument("--file", default="inventory.json", help="data file (default: %(default)s)")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add an item or more stock of it")
    add.add_argument("name")
    add.add_argument("quantity", type=int)
    add.add_argument("--min", dest="min_stock", type=int, help="minimum stock level")
    add.set_defaults(handler=_add)

    remove = commands.add_parser("remove", help="delete an item")
    remove.add_argument("name")
    remove.set_defaults(handler=_remove)

    commands.add_parser("list", help="list all items").set_defaults(handler=_list)
    commands.add_parser("low", help="list items below minimum stock").set_defaults(handler=_low)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.handler(storage.load(args.file), args)
    except InventoryError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0
