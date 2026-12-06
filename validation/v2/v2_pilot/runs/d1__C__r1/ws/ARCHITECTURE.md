# Architecture

A command-line inventory manager using only the Python standard library.

    python3 -m inventory [--file PATH] add NAME QUANTITY [--min N]
    python3 -m inventory [--file PATH] remove NAME
    python3 -m inventory [--file PATH] list
    python3 -m inventory [--file PATH] low
    python3 -m unittest            # run the tests from the project root

## How a command flows

`cli` parses the arguments, loads the data through `storage`, calls `service`,
saves through `storage` if the command changed something, and prints the result.
`service` works only on an in-memory `{name: Item}` dictionary and does no file
or console I/O.

## Behaviour to know about

- `add` on an existing name adds to its quantity; `--min` replaces its minimum.
- `remove` deletes the whole item. There is no command to reduce a quantity.
- "Below minimum" means quantity is strictly less than the minimum.
- Names are case-sensitive and surrounding spaces are stripped.
- The data file defaults to `inventory.json` in the current directory.
- There is no file locking: two commands running at once can lose an update.

## Source files

- `inventory/__init__.py` - marks the package.
- `inventory/__main__.py` - entry point for `python3 -m inventory`.
- `inventory/cli.py` - argument parsing, command handlers and output.
- `inventory/service.py` - add, remove, list and low-stock operations.
- `inventory/storage.py` - loads and saves the JSON file.
- `inventory/models.py` - `Item`, its validation and `InventoryError`.
- `tests/__init__.py` - makes the tests discoverable as a package.
- `tests/test_cli.py` - end-to-end tests of the commands.
- `tests/test_service.py` - tests of the inventory operations.
- `tests/test_storage.py` - tests of loading and saving.

## Dependencies

Imports of the `inventory` package itself (`inventory/__init__.py`, run implicitly) are not listed.

inventory/__main__.py -> inventory/cli.py
inventory/cli.py -> inventory/service.py
inventory/cli.py -> inventory/storage.py
inventory/cli.py -> inventory/models.py
inventory/service.py -> inventory/models.py
inventory/storage.py -> inventory/models.py
tests/test_cli.py -> inventory/cli.py
tests/test_service.py -> inventory/service.py
tests/test_service.py -> inventory/models.py
tests/test_storage.py -> inventory/storage.py
tests/test_storage.py -> inventory/models.py
