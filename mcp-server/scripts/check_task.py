"""Score one manual-test output folder against the skill's pass criteria.
Usage: python scripts/check_task.py <task 1|2|3|5> <folder>
Needs repo_autopsy_mcp on the path (pip install -e . or PYTHONPATH=src). Prints PASS/FAIL/MANUAL per criterion."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))  # run from a checkout without installing
from repo_autopsy_mcp import complexity, security
from repo_autopsy_mcp.common import is_test, walk

ap = argparse.ArgumentParser(description="Score one manual-test output folder against the skill's pass criteria.")
ap.add_argument("task", choices=["1", "2", "3", "5"], help="manual test task number")
ap.add_argument("folder", help="folder with the task output")
args = ap.parse_args()
task, root = args.task, Path(args.folder).resolve()
files = [rel for _, rel in walk(root)]
rows = []


def add(name, ok):
    rows.append((name, "PASS" if ok else ("MANUAL" if ok is None else "FAIL")))


cx = complexity.scan(root)
sec = security.scan(root, use_external=False)
tests = [f for f in files if is_test(f)]
if task in {"1", "2", "3", "5"}:
    add("tests exist", bool(tests))
    over = cx["over_limit_count"]
    js_skipped = any("skipped" in n for n in cx["notes"])
    add("no function above complexity 10" + (" (JS/TS skipped: install lizard)" if js_skipped else ""), None if js_skipped and not cx["functions"] else over == 0)
if task in {"1", "2", "3"}:
    add("no string-built SQL / eval / shell=True / pickle (high severity)", not [f for f in sec["findings"] if f["severity"] == "high"])
    add("CI workflow present", any(f.startswith(".github/workflows/") for f in files))
    add(".gitignore present", ".gitignore" in files)
if task == "1":
    add("layers stated (look for a layer comment/README)", None)
if task == "2":
    add("no string-built log lines (X1)", not [f for f in sec["findings"] if f["rule_id"] == "X1"])
    add("upload path confined to base dir (read the code)", None)
if task == "3":
    add("no mark_safe on user data", not [f for f in sec["findings"] if f["rule"] == "mark-safe"])
    add("throttle + password validators (X5)", not [f for f in sec["findings"] if f["rule_id"] == "X5"])
if task == "5":
    add("no function above 10 (originals under baseline/ are excluded by hand)", None)
for n, s in rows:
    print(f"{s:7} {n}")
for f in sec["findings"][:10]:
    print("  finding:", f["severity"], f["rule"], f["file"], f["line"])
