# Architecture

A command-line inventory manager using only the Python 3 standard library.
Run these from the project root:

```
python3 -m inventory add widget 2 --min 5
python3 -m inventory list
python3 -m inventory low
python3 -m inventory remove widget
python3 -m unittest -v
```

Data is stored in `inventory.json` in the current directory. To use another file,
put `--file PATH` before the command.

## How it fits together

A command goes through the CLI, then the service (rules), then storage (JSON).
The CLI uses the formatting module to print tables. Expected failures raise
`InventoryError`, which the CLI prints to stderr before exiting with status 1.
Invalid command-line syntax is rejected by `argparse` with status 2.

Behaviour to know about:

- Names are unique and case-sensitive. Surrounding spaces are removed.
- `add` rejects an existing name. There is no command to change a quantity.
- `remove` deletes the whole item.
- An item is low when its quantity is strictly below its own minimum (default 0).
- Saving replaces the file through a temporary file. There is no locking, so
  simultaneous writers can lose each other's changes.

## Source files

- `inventory/__init__.py`: marks `inventory` as a package.
- `inventory/__main__.py`: entry point for `python3 -m inventory`.
- `inventory/cli.py`: parses arguments, runs commands and prints results.
- `inventory/formatting.py`: renders items as a text table.
- `inventory/service.py`: add, remove, list and low-stock operations.
- `inventory/storage.py`: loads and saves the JSON file.
- `inventory/models.py`: the `Item` type, its validation and `InventoryError`.
- `tests/__init__.py`: lets `unittest` discover the tests.
- `tests/test_cli.py`: tests CLI output and exit codes.
- `tests/test_service.py`: tests inventory operations and handling of a corrupt file.

## Dependencies

Each line means the first file imports the second. Only explicit imports are
listed, not the implicit loading of a package's `__init__.py`.

inventory/__main__.py -> inventory/cli.py
inventory/cli.py -> inventory/formatting.py
inventory/cli.py -> inventory/models.py
inventory/cli.py -> inventory/service.py
inventory/formatting.py -> inventory/models.py
inventory/service.py -> inventory/models.py
inventory/service.py -> inventory/storage.py
inventory/storage.py -> inventory/models.py
tests/test_cli.py -> inventory/cli.py
tests/test_service.py -> inventory/models.py
tests/test_service.py -> inventory/service.py
