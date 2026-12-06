"""Repo Autopsy MCP server."""
from importlib.metadata import PackageNotFoundError, version as _version

FALLBACK_VERSION = "0.2.3"  # used when running from a source folder that is not installed; a test keeps it equal to pyproject.toml
try:
    __version__ = _version("repo-autopsy-mcp")
except PackageNotFoundError:
    __version__ = FALLBACK_VERSION
