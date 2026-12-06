# Architecture

A command-line todo manager (Python 3.12, standard library only). Run with `python3 -m todo <command>`; run tests with `python3 -m unittest discover -s tests -t .`.

Data flow: `cli` parses arguments and calls `services`, which operate on the `models` held in a `Database`; `storage` loads/saves that `Database` as JSON. `utils` is a leaf package. The dependency direction is cli -> services -> models -> utils, with storage depending only on models and utils.

Data file: `--file`, else `$TODO_FILE`, else `~/.todo.json`.

## Source files

- `tests/__init__.py` — Marks the tests package (no code).
- `tests/test_todo.py` — Unit tests for dates, recurrence, services, report and a CLI round trip.
- `todo/__init__.py` — Top-level package; defines `__version__`.
- `todo/__main__.py` — Entry point for `python3 -m todo`; calls `main()` and exits with its code.
- `todo/cli/__init__.py` — Marks the CLI package (no code).
- `todo/cli/app.py` — `main()`: parses args, loads the store, dispatches to a handler, saves, prints.
- `todo/cli/commands.py` — One handler function per subcommand plus the `HANDLERS` dispatch table.
- `todo/cli/formatting.py` — Renders tasks and the report dict as text.
- `todo/cli/parser.py` — Builds the argparse parser and subcommands.
- `todo/models/__init__.py` — Marks the models package (no code).
- `todo/models/database.py` — `Database` dataclass: tasks, projects and the next task id.
- `todo/models/project.py` — `Project` dataclass.
- `todo/models/recurrence.py` — `Recurrence` rule (every N days/weeks/months), parsing and next-date calculation.
- `todo/models/task.py` — `Task` dataclass with overdue check.
- `todo/services/__init__.py` — Marks the services package (no code).
- `todo/services/filters.py` — Filters tasks by project, tag, done and overdue state, and sorts them.
- `todo/services/report.py` — Builds the summary report data (counts, overdue, due this week, by project/tag).
- `todo/services/task_service.py` — `TaskService`: add/remove/complete tasks, add projects, spawn recurring tasks.
- `todo/storage/__init__.py` — Marks the storage package (no code).
- `todo/storage/json_store.py` — `JsonStore`: loads and atomically saves the `Database` to a JSON file.
- `todo/storage/serializer.py` — Converts models to and from JSON-compatible dicts.
- `todo/utils/__init__.py` — Marks the utils package (no code).
- `todo/utils/dates.py` — Date parsing (`today`, `+3d`, ISO) and month arithmetic.

## Dependencies

Internal imports only (`from_file -> to_file` means from_file imports to_file). Package `__init__.py` files import nothing.

`tests/test_todo.py` -> `todo/cli/app.py`
`tests/test_todo.py` -> `todo/models/database.py`
`tests/test_todo.py` -> `todo/models/recurrence.py`
`tests/test_todo.py` -> `todo/services/report.py`
`tests/test_todo.py` -> `todo/services/task_service.py`
`tests/test_todo.py` -> `todo/storage/json_store.py`
`tests/test_todo.py` -> `todo/utils/dates.py`
`todo/__main__.py` -> `todo/cli/app.py`
`todo/cli/app.py` -> `todo/cli/commands.py`
`todo/cli/app.py` -> `todo/cli/parser.py`
`todo/cli/app.py` -> `todo/services/task_service.py`
`todo/cli/app.py` -> `todo/storage/json_store.py`
`todo/cli/commands.py` -> `todo/cli/formatting.py`
`todo/cli/commands.py` -> `todo/models/recurrence.py`
`todo/cli/commands.py` -> `todo/services/filters.py`
`todo/cli/commands.py` -> `todo/services/report.py`
`todo/cli/commands.py` -> `todo/services/task_service.py`
`todo/cli/commands.py` -> `todo/utils/dates.py`
`todo/cli/formatting.py` -> `todo/models/task.py`
`todo/models/database.py` -> `todo/models/project.py`
`todo/models/database.py` -> `todo/models/task.py`
`todo/models/recurrence.py` -> `todo/utils/dates.py`
`todo/models/task.py` -> `todo/models/recurrence.py`
`todo/services/filters.py` -> `todo/models/task.py`
`todo/services/report.py` -> `todo/models/database.py`
`todo/services/report.py` -> `todo/services/filters.py`
`todo/services/task_service.py` -> `todo/models/database.py`
`todo/services/task_service.py` -> `todo/models/project.py`
`todo/services/task_service.py` -> `todo/models/recurrence.py`
`todo/services/task_service.py` -> `todo/models/task.py`
`todo/storage/json_store.py` -> `todo/models/database.py`
`todo/storage/json_store.py` -> `todo/storage/serializer.py`
`todo/storage/serializer.py` -> `todo/models/database.py`
`todo/storage/serializer.py` -> `todo/models/project.py`
`todo/storage/serializer.py` -> `todo/models/recurrence.py`
`todo/storage/serializer.py` -> `todo/models/task.py`
`todo/storage/serializer.py` -> `todo/utils/dates.py`
