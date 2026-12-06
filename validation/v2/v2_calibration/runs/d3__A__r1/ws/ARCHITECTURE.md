# Architecture

A small text pipeline: plugins from the `plugins` package are applied, in a configured order, to an input text file, and a report is printed.

Run: `python3 main.py sample.txt [--config config.json]` (config: `{"order": ["lowercase", "word_count"]}`).
Test: `python3 -m unittest discover -s tests`.

## Source files

- `main.py`: CLI entry point; wires config, pipeline and report together.
- `textpipe/__init__.py`: marks `textpipe` as a package (empty).
- `textpipe/config.py`: default plugin order and loading an order from a JSON file.
- `textpipe/loader.py`: discovers and imports every plugin module in the `plugins` package.
- `textpipe/pipeline.py`: runs the plugins in order over the text and collects stats.
- `textpipe/report.py`: formats the final text report.
- `plugins/__init__.py`: the plugins package; documents the plugin contract (`NAME`, `run(text, stats)`).
- `plugins/lowercase.py`: plugin that lowercases the text.
- `plugins/strip_punctuation.py`: plugin that removes punctuation characters.
- `plugins/word_count.py`: plugin that records total and unique word counts in stats.
- `tests/test_pipeline.py`: unit tests for discovery, ordering, errors and the report.

## Adding a plugin

Add `plugins/<name>.py` defining `NAME` and `run(text, stats) -> str`, then put `NAME` in the order. No other code changes needed; the loader finds it by scanning the package. Plugin modules do not import each other or `textpipe`, so they have no internal dependencies.

## Dependencies

main.py -> textpipe/config.py
main.py -> textpipe/pipeline.py
main.py -> textpipe/report.py
textpipe/pipeline.py -> textpipe/loader.py
textpipe/loader.py -> plugins/__init__.py
tests/test_pipeline.py -> textpipe/config.py
tests/test_pipeline.py -> textpipe/loader.py
tests/test_pipeline.py -> textpipe/pipeline.py
tests/test_pipeline.py -> textpipe/report.py

Note: `textpipe/loader.py` also imports the individual plugin modules dynamically at runtime (via `importlib`), so those links are not listed above.
