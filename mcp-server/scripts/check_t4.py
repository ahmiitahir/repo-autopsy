"""Check an architecture explanation against the repository it describes.
Usage: python scripts/check_t4.py <repo folder> <answer.md>
Save Claude's full answer to a text file first. Prints path accuracy, the real import-cycle count, and phrases to review by hand."""
import argparse
import sys
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))  # run from a checkout without installing
from repo_autopsy_mcp import cycles
from repo_autopsy_mcp.common import walk

ap = argparse.ArgumentParser(description="Check an architecture explanation against the repository it describes.")
ap.add_argument("repo", help="repository folder")
ap.add_argument("answer", help="text file with the full answer to check")
args = ap.parse_args()
repo, ans = Path(args.repo).resolve(), Path(args.answer).read_text(errors="ignore")
files = {rel for _, rel in walk(repo)}
dirs = {"/".join(f.split("/")[:i]) for f in files for i in range(1, len(f.split("/")))}
SKIP = {".claude/", "node_modules/"}
EXT = r"(?:py|ts|tsx|js|jsx|json|toml|cfg|ini|md|yml|yaml|txt|html|css|sql|sh|rst)"
ticked = set(re.findall(r"`([^`\s]+)`", ans))
prose = set(re.findall(r"(?<![\w/.])((?:\.?[\w.-]+/)+[\w.-]*)", ans))
tops = {f.split("/")[0] for f in files} | {d.split("/")[0] for d in dirs}
bare = set(re.findall(rf"(?<![\w/.])([\w-]+\.{EXT})(?=[:\s,.)\]]|$)", ans))
paths = set()
for c in ticked | prose | bare:
    from_prose = c not in ticked and c not in bare
    c = c.strip("()[]`").rstrip(".,;:")  # keep a leading dot: .github and .env are real paths
    c = re.sub(r"^\.{2,}(?=[\w.])", "", c)  # an ellipsis in front of a path is not part of it
    c = re.sub(r":\d+(-\d+)?$", "", c)  # drop :line suffixes
    if from_prose and not re.search(rf"\.{EXT}$", c) and c.split("/")[0] not in tops:
        continue  # prose like "HTTP/2" or "I/O" is not a path claim
    if "://" in c or c.startswith(("http", "-", "@")) or len(c) < 3:
        continue
    if "/" in c or re.search(rf"\.{EXT}$", c):
        paths.add(re.sub(r"^\./", "", c).rstrip("/"))
paths = {p for p in paths if p and not p.startswith(".claude")}


def exists(p):
    return p in files or p in dirs or any(f.endswith("/" + p) for f in files) or any(d.endswith("/" + p) for d in dirs)


bad = sorted(p for p in paths if not exists(p))
print(f"paths named: {len(paths)}  missing: {len(bad)}  missing rate: {len(bad) / len(paths):.1%}" if paths else "no paths found in the answer")
for p in bad[:40]:
    print("  MISSING:", p)
# file:line references: check the line exists
lines_bad = []
n_line_refs = 0
for name, ln in re.findall(rf"([\w/.-]+\.{EXT}):(\d+)", ans):
    hit = [f for f in files if f == name or f.endswith("/" + name)]
    if hit:
        n_line_refs += 1
        total = len((repo / hit[0]).read_text(errors="ignore").splitlines())
        if int(ln) > total:
            lines_bad.append(f"{name}:{ln} (file has {total} lines)")
print(f"file:line references checked: {n_line_refs}  beyond end of file: {len(lines_bad)}")
for x in lines_bad[:10]:
    print("  BAD LINE:", x)
cy = cycles.scan(repo)
print(f"\nimport-graph cycles in the repo: {cy['cycles']} (files in cycles: {cy['files_in_cycles_pct']}%). Counts every import, including type-only and in-function imports, so it can overstate load-time cycles.")
for c in cy["cycle_members"][:5]:
    print("  cycle:", " <-> ".join(c[:5]))
low = ans.lower()
print("\nanswer mentions a cycle check:", bool(re.search(r"cycle|circular", low)))
print("answer labels uncertainty (not verified / inferred / unverified / not run):", bool(re.search(r"not verified|unverified|inferred|not run|could not|did not run|assum", low)))
rate = sorted(set(re.findall(r"\b(well[- ]designed|clean(?:ly)?|excellent|high[- ]quality|elegant|maintainable|robust|poorly|messy|good design|solid)\b", low)))
print("quality-rating words to review by hand (are they backed by a measurement?):", rate or "none")
