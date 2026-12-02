"""The server's own source stays inside its own complexity convention (no function above 15)."""
from pathlib import Path

from repo_autopsy_mcp import complexity

SRC = Path(__file__).resolve().parent.parent / "src"
MAX_COMPLEXITY = 15


def test_no_function_above_limit():
    r = complexity.scan(SRC, limit=MAX_COMPLEXITY)
    assert not r["notes"], r["notes"]
    assert r["functions"] > 50
    assert r["worst"] == [], [(f["file"], f["function"], f["complexity"]) for f in r["worst"]]
