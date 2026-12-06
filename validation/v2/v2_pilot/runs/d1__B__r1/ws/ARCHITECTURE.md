# Architecture

A command-line inventory manager using only the Python 3 standard library.

## Usage

Run from the project root. `--file` goes before the command and defaults to
`inventory.json` in the current directory.

    python3 -m inventory add widget 2 --min 5
    python3 -m inventory list
    python3 -m inventory low
    python3 -m inventory remove widget
    python3 -m inventory --file other.json list

Tests: `python3 -m unittest -v`

## Source files

- `inventory/__init__.py`: marks the package and states the import direction.
- `inventory/__main__.py`: entry point for `python3 -m inventory`.
- `inventory/cli.py`: parses arguments, runs a command, prints results and errors.
- `inventory/service.py`: add, remove, list and low-stock operations in memory.
- `inventory/storage.py`: loads and saves the JSON data file.
- `inventory/models.py`: the `Item` record, its validation and `InventoryError`.
- `tests/__init__.py`: makes the tests discoverable by `unittest`.
- `tests/test_cli.py`: tests the commands from arguments to exit code and output.
- `tests/test_service.py`: tests the inventory operations.
- `tests/test_storage.py`: tests saving, loading and rejection of bad data.

## How a command flows

`cli.main` loads the file through `storage`, calls `service`, and for `add` and
`remove` saves the result. `service` never touches files or prints.
Expected failures are raised as `InventoryError`; `cli.main` prints them and
returns exit code 1.

## Behaviour to know

- Item names are unique and case-sensitive. Surrounding spaces are stripped.
- Adding an existing name is an error. There is no command to change a quantity.
- `remove` deletes the whole item.
- "Below minimum" means `quantity < min_stock`; equal is not low.
- Saving replaces the file in one step, but there is no locking: two commands
  running at once can lose one change.

## Dependencies

Explicit imports between project files. Python also runs a package's
`__init__.py` on import; those implicit links are not listed.

```
inventory/__main__.py -> inventory/cli.py
inventory/cli.py -> inventory/service.py
inventory/cli.py -> inventory/models.py
inventory/cli.py -> inventory/storage.py
inventory/service.py -> inventory/models.py
inventory/storage.py -> inventory/models.py
tests/test_cli.py -> inventory/cli.py
tests/test_service.py -> inventory/service.py
tests/test_service.py -> inventory/models.py
tests/test_storage.py -> inventory/models.py
tests/test_storage.py -> inventory/storage.py
```
