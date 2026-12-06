# Architecture

A small text-processing pipeline. `main.py` reads a text file, applies the plugins named in a configured order (default: lowercase, strip punctuation, count words), and prints a report.

Plugins live one-per-module in the `plugins/` package. Each defines `NAME` and `run(text, metrics) -> text`. To add one, drop a new module there; it is discovered automatically at runtime via `pkgutil`/`importlib` (so there is no static import of individual plugin modules). Plugins may write results into the shared `metrics` dict, which the report prints.

Run: `python3 main.py sample.txt [--config order.json]`. Tests: `python3 -m unittest discover -s tests`.

## Source files

- `main.py` - CLI entry point: parses args, wires config, runner and report together.
- `pipeline/__init__.py` - package marker for the pipeline engine.
- `pipeline/config.py` - provides the ordered list of plugin names (default or from a JSON file).
- `pipeline/loader.py` - discovers plugin modules in the plugins package and returns them in the requested order.
- `pipeline/runner.py` - applies the loaded plugins in sequence to the text and collects metrics.
- `pipeline/report.py` - formats the final text report.
- `plugins/__init__.py` - package marker and plugin contract documentation.
- `plugins/lowercase.py` - plugin that lowercases the text.
- `plugins/strip_punctuation.py` - plugin that removes punctuation characters.
- `plugins/word_count.py` - plugin that records total/unique word counts and top words in metrics.
- `tests/test_pipeline.py` - unit tests for discovery, ordering, running and reporting.

## Dependencies

main.py -> pipeline/config.py
main.py -> pipeline/report.py
main.py -> pipeline/runner.py
pipeline/runner.py -> pipeline/loader.py
pipeline/loader.py -> plugins/__init__.py
tests/test_pipeline.py -> pipeline/loader.py
tests/test_pipeline.py -> pipeline/runner.py
tests/test_pipeline.py -> pipeline/report.py
