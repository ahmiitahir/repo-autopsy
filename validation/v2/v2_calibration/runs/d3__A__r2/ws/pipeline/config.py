"""Pipeline configuration: ordered list of plugin names."""
import json

DEFAULT_ORDER = ["lowercase", "strip_punctuation", "word_count"]


def load_order(path=None):
    """Return plugin order from a JSON file ({"order": [...]}) or the default."""
    if path is None:
        return list(DEFAULT_ORDER)
    with open(path, encoding="utf-8") as f:
        return list(json.load(f)["order"])
