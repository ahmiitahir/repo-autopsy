# Architecture

A command-line todo manager (`python3 -m todoapp ...`) with projects, tags, due dates, recurring tasks, JSON storage and a report command. Data lives in `~/.todo.json` unless `--file` or `$TODO_FILE` is given. Flow: CLI parses arguments, the service layer applies the business rules, the storage layer reads and writes JSON, and the reports layer formats output. Run tests with `python3 -m unittest discover -s tests -t .`.

## Source files

- `todoapp/__main__.py` - Entry point for ; calls the CLI runner.
- `todoapp/cli/__init__.py` - Package marker for the CLI layer.
- `todoapp/cli/parser.py` - argparse definition of all subcommands and options.
- `todoapp/cli/commands.py` - Dispatches parsed commands to the service and printers; returns exit codes.
- `todoapp/models/__init__.py` - Package marker for domain models.
- `todoapp/models/task.py` - Task dataclass with overdue check.
- `todoapp/models/project.py` - Project dataclass with name normalisation and validation.
- `todoapp/models/recurrence.py` - Recurrence rule parsing (daily/weekly/monthly/Nd/Nw/Nm) and next-date calculation.
- `todoapp/services/__init__.py` - Package marker for business logic.
- `todoapp/services/task_service.py` - TaskService: add, complete, delete and list tasks and projects, persisting after each change.
- `todoapp/services/filters.py` - Filters and sorts tasks by project, tag, status, overdue and due date.
- `todoapp/services/recurring.py` - Builds the next occurrence of a recurring task when one is completed.
- `todoapp/storage/__init__.py` - Package marker for persistence.
- `todoapp/storage/jsonstore.py` - Database container and JsonStore with atomic JSON file load/save.
- `todoapp/storage/serializer.py` - Converts Task and Project objects to and from JSON-ready dicts.
- `todoapp/reports/__init__.py` - Package marker for reporting.
- `todoapp/reports/report.py` - Computes report statistics (totals, overdue, per project, per tag).
- `todoapp/reports/formatting.py` - Renders task lists and the report as plain text.
- `todoapp/utils/__init__.py` - Package marker for helpers.
- `todoapp/utils/dates.py` - Parses dates such as YYYY-MM-DD, today, tomorrow, +3d, +2w.
- `todoapp/__init__.py` - Top-level package marker.
- `tests/__init__.py` - Package marker for tests.
- `tests/test_todo.py` - Unit tests for dates, recurrence, service, report and CLI.

## Dependencies

`todoapp/cli/commands.py -> todoapp/cli/parser.py`
`todoapp/cli/commands.py -> todoapp/reports/formatting.py`
`todoapp/cli/commands.py -> todoapp/reports/report.py`
`todoapp/cli/commands.py -> todoapp/services/task_service.py`
`todoapp/cli/commands.py -> todoapp/storage/jsonstore.py`
`todoapp/cli/commands.py -> todoapp/utils/dates.py`
`todoapp/models/task.py -> todoapp/models/recurrence.py`
`todoapp/reports/formatting.py -> todoapp/models/task.py`
`todoapp/reports/report.py -> todoapp/models/task.py`
`todoapp/services/filters.py -> todoapp/models/task.py`
`todoapp/services/recurring.py -> todoapp/models/task.py`
`todoapp/services/task_service.py -> todoapp/models/project.py`
`todoapp/services/task_service.py -> todoapp/models/recurrence.py`
`todoapp/services/task_service.py -> todoapp/models/task.py`
`todoapp/services/task_service.py -> todoapp/services/filters.py`
`todoapp/services/task_service.py -> todoapp/services/recurring.py`
`todoapp/services/task_service.py -> todoapp/storage/jsonstore.py`
`todoapp/storage/jsonstore.py -> todoapp/models/project.py`
`todoapp/storage/jsonstore.py -> todoapp/models/task.py`
`todoapp/storage/jsonstore.py -> todoapp/storage/serializer.py`
`todoapp/storage/serializer.py -> todoapp/models/project.py`
`todoapp/storage/serializer.py -> todoapp/models/recurrence.py`
`todoapp/storage/serializer.py -> todoapp/models/task.py`
`todoapp/__main__.py -> todoapp/cli/commands.py`
`tests/test_todo.py -> todoapp/cli/commands.py`
`tests/test_todo.py -> todoapp/models/recurrence.py`
`tests/test_todo.py -> todoapp/reports/report.py`
`tests/test_todo.py -> todoapp/services/task_service.py`
`tests/test_todo.py -> todoapp/storage/jsonstore.py`
`tests/test_todo.py -> todoapp/utils/dates.py`
