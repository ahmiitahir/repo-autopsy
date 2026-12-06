"""Discovers and imports plugin modules from the plugins package."""
import importlib
import pkgutil

import plugins


def discover():
    """Return {plugin NAME: module} for every module in the plugins package."""
    found = {}
    for info in pkgutil.iter_modules(plugins.__path__):
        mod = importlib.import_module(f"{plugins.__name__}.{info.name}")
        if hasattr(mod, "NAME") and hasattr(mod, "run"):
            found[mod.NAME] = mod
    return found


def load(order):
    """Return plugin modules in the requested order; error on unknown names."""
    available = discover()
    missing = [n for n in order if n not in available]
    if missing:
        raise KeyError(f"unknown plugin(s): {', '.join(missing)}")
    return [available[n] for n in order]
