# Architecture

A small CLI inventory manager. Data is stored in a JSON file (default `inventory.json`).
Run with `python3 -m inventory [--file F] {add NAME QTY [--min N] | remove NAME | list | low}`.
Run tests with `python3 -m unittest discover -s tests`.

## Source files

- `inventory/__init__.py`: marks `inventory` as a package (empty).
- `inventory/__main__.py`: entry point for `python -m inventory`; calls `cli.main`.
- `inventory/cli.py`: argparse setup, command dispatch, output and error handling.
- `inventory/service.py`: business logic (add, remove, list, low-stock) on an in-memory dict.
- `inventory/storage.py`: reads and writes the item dict to the JSON file.
- `inventory/models.py`: the `Item` dataclass and its dict conversion and low-stock check.
- `tests/test_inventory.py`: unittest tests for service, storage and CLI.

## Dependencies

inventory/__main__.py -> inventory/cli.py
inventory/cli.py -> inventory/service.py
inventory/cli.py -> inventory/storage.py
inventory/service.py -> inventory/models.py
inventory/storage.py -> inventory/models.py
tests/test_inventory.py -> inventory/service.py
tests/test_inventory.py -> inventory/storage.py
tests/test_inventory.py -> inventory/cli.py
