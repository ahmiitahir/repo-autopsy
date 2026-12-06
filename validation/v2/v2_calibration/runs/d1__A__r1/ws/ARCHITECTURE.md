# Architecture

A small command-line inventory manager. Items are stored in a JSON file
(default `inventory.json`). Run with `python3 main.py [--file F] add|remove|list|low`;
run tests with `python3 -m unittest discover -s tests`.

## Source files

- `main.py` - program entry point; calls the CLI.
- `inventory/__init__.py` - package marker.
- `inventory/cli.py` - argparse command-line interface and output formatting.
- `inventory/manager.py` - `Inventory` class implementing add, remove, list and low-stock logic.
- `inventory/models.py` - `Item` dataclass and its dict conversion.
- `inventory/storage.py` - loads and saves the item list as JSON.
- `tests/test_inventory.py` - unit tests for the manager and CLI.

## Dependencies

main.py -> inventory/cli.py
inventory/cli.py -> inventory/manager.py
inventory/manager.py -> inventory/models.py
inventory/manager.py -> inventory/storage.py
inventory/storage.py -> inventory/models.py
tests/test_inventory.py -> inventory/manager.py
tests/test_inventory.py -> inventory/cli.py
