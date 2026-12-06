"""Discovers and imports plugin modules from the plugins package."""
import importlib
import pkgutil

import plugins


def discover():
    """Return {name: module} for every plugin module in the plugins package."""
    found = {}
    for info in pkgutil.iter_modules(plugins.__path__):
        mod = importlib.import_module(f"{plugins.__name__}.{info.name}")
        found[getattr(mod, "NAME", info.name)] = mod
    return found
