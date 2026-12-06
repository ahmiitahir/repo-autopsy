"""Applies plugins in a configured order."""
from textpipe.loader import discover


def run_pipeline(text, order):
    available = discover()
    unknown = [n for n in order if n not in available]
    if unknown:
        raise KeyError(f"unknown plugin(s): {', '.join(unknown)}")
    stats = {}
    for name in order:
        text = available[name].run(text, stats)
    return text, stats
