"""Run Repo Autopsy's one-call report on a folder, with no AI client needed.
Usage: python scripts/try_it.py <project folder> [--offline] [--json]
Prints per-area statuses and the fix-first list. --offline stops the dependency lookup (package names and versions go to OSV otherwise).
--json prints the full report. Needs the package installed (pip install -e .) or run from a checkout."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))  # run from a checkout without installing
from repo_autopsy_mcp import server

ap = argparse.ArgumentParser(description="Run quality_report on a folder and print a short summary.")
ap.add_argument("folder", help="project folder to check (read-only)")
ap.add_argument("--offline", action="store_true", help="no network: skip the OSV dependency lookup")
ap.add_argument("--json", action="store_true", help="print the full report as JSON")
args = ap.parse_args()

root = Path(args.folder).expanduser().resolve()
if not root.is_dir():
    sys.exit("Not a folder: %s" % root)
try:
    report = server.quality_report(str(root), offline=True if args.offline else None)
except Exception as e:  # a failing tool should be reported, not hidden
    sys.exit("The report failed: %s: %s" % (type(e).__name__, e))
if args.json:
    print(json.dumps(report, indent=2))
    sys.exit(0)

print("Repo Autopsy report for %s\n" % root)
for area, status in report["status"].items():
    print("  %-13s %s" % (area, status))
proj = report["project"]
print("\n  %s, %d source files, %d lines, %d test files" % (proj["primary_language"], proj["source_files"], proj["source_loc"], proj["test_files"]))
print("\nFix first:")
for line in report["to_fix_first"][:10] or ["(nothing)"]:
    print("  -", line)
if len(report["to_fix_first"]) > 10:
    print("  ... and %d more (use --json to see all)" % (len(report["to_fix_first"]) - 10))
for note in report["notes"]:
    print("\nNote:", note)
print("\n" + report["caveat"])
