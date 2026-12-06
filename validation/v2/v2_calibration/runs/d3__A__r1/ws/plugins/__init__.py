"""Plugin package: one module per plugin.

Each plugin module defines ``NAME`` (str) and ``run(text, stats) -> str``.
Plugins may record results in the ``stats`` dict for the report.
"""
