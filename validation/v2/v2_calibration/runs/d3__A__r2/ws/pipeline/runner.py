"""Applies plugins in order to a text."""
from pipeline.loader import load


def run_pipeline(text, order):
    """Return (processed_text, metrics) after applying plugins in order."""
    metrics = {}
    for plugin in load(order):
        text = plugin.run(text, metrics)
    return text, metrics
