"""Pipeline configuration: plugin order, optionally overridden by a JSON file."""
import json

DEFAULT_ORDER = ["lowercase", "strip_punctuation", "word_count"]


def load_order(path=None):
    if path is None:
        return list(DEFAULT_ORDER)
    with open(path, encoding="utf-8") as f:
        return list(json.load(f)["order"])
