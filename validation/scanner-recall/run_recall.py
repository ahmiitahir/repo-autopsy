"""Run the scanner against real vulnerabilities, in the code as it stood before the fix.

For each target in targets.csv: fetch the fixing commit and its parent, check out the parent (the
vulnerable state), run scan_security on it, and record whether any finding lands on a line the fix
later changed. Scoring is fixed in PREREGISTRATION_scanner_recall.md; nothing here is decided after
seeing results.

    python run_recall.py                      # all targets in targets.csv
    python run_recall.py --limit 10
    python run_recall.py --work ~/recall_work --keep

Needs network and git. Writes results.csv and run_funnel.json, appending as it goes, so it can be
re-run and will skip targets already recorded.
"""
import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "mcp-server" / "src"))   # validation/scanner-recall -> mcp-server/src
from repo_autopsy_mcp import security                                 # noqa: E402

SCANNED_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
WINDOWS = (0, 10, 25)          # preregistered: primary is 10, the others are sensitivity
PRIMARY_WINDOW = 10
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+")
# Amendment 1: an exploratory label, computed from the tree, never by judgement.
FRAMEWORKS = ("flask", "django", "fastapi", "starlette", "express", "koa", "fastify", "hono", "nestjs")

# Preregistered CWE -> rule mapping. Addendum 4: six of the original fifteen ids named
# rules the scanner cannot emit, so those CWE rows could never score. Corrected to the
# ids the scanner actually uses; phantom entries with no counterpart were dropped.
CLASS_RULES = {
    918: ["ssrf-dynamic-url", "urlopen-dynamic"],
    22: ["path-from-request"],
    89: ["sql-string-built"],
    94: ["eval-exec"], 95: ["eval-exec"],
    78: ["shell-true", "exec-interpolated"], 77: ["shell-true", "exec-interpolated"],
    79: ["mark-safe", "html-injection"],
    502: ["pickle-load"],
    327: ["weak-hash"], 328: ["weak-hash"],
    295: ["tls-verify-off"],
}


def git(args, cwd, timeout=300):
    return subprocess.run(["git"] + args, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)


def changed_pre_image_lines(root, sha):
    """{path: set(line numbers in the parent)} for the lines the fix removed or replaced."""
    out = git(["show", "--unified=0", "--format=", "--no-color", sha], root).stdout
    files, path = {}, None
    for line in out.splitlines():
        if line.startswith("--- a/"):
            path = line[6:]
        elif line.startswith("--- /dev/null"):
            path = None
        elif line.startswith("+++ ") and path is None:
            path = None
        elif line.startswith("@@") and path:
            m = HUNK.match(line)
            if m:
                start, count = int(m.group(1)), int(m.group(2) or 1)
                if count:
                    files.setdefault(path, set()).update(range(start, start + count))
                else:                       # pure insertion: anchor on the line it was inserted after
                    files.setdefault(path, set()).add(max(start, 1))
    return files


def repo_style(root):
    """"application-style" when the scanned tree imports a web framework, else "library-style" (Amendment 1)."""
    pats = tuple(FRAMEWORKS)
    n = 0
    for p in Path(root).rglob("*"):
        if p.suffix not in SCANNED_EXT or ".git" in p.parts or "node_modules" in p.parts:
            continue
        n += 1
        if n > 4000:
            break
        try:
            head = p.read_text(errors="replace")[:4000].lower()
        except Exception:
            continue
        if any(("import " + f) in head or ("from " + f) in head or ("require('" + f) in head or ('require("' + f) in head for f in pats):
            return "application-style"
    return "library-style"


def score(findings, changed, cwe):
    """Pre-specified scoring. Returns a dict of booleans and the best matching finding."""
    scope = {p: ls for p, ls in changed.items() if Path(p).suffix in SCANNED_EXT}
    cls = set(CLASS_RULES.get(cwe, []))
    # Addendum 2: a comparator's rules are matched to the target CWE by the metadata the rule
    # itself declares. Our scanner declares none, so for it this falls back to CLASS_RULES and
    # behaves exactly as before: findings without a "cwes" key score identically to the first run.
    def _is_class(f):
        return f["rule"] in cls or cwe in f.get("cwes", ())
    res = {"scope_files": len(scope), "repo_findings": len(findings), "in_scope_findings": 0, "best": ""}
    for w in WINDOWS:
        res["class_line_hit_w%d" % w] = False
        res["any_line_hit_w%d" % w] = False
    res["class_file_hit"] = False
    res["any_file_hit"] = False
    for f in findings:
        lines = scope.get(f["file"])
        if lines is None:
            continue
        res["in_scope_findings"] += 1
        res["any_file_hit"] = True
        if _is_class(f):
            res["class_file_hit"] = True
        dist = min((abs(f["line"] - n) for n in lines), default=10 ** 9) if f.get("line") else 10 ** 9
        for w in WINDOWS:
            if dist <= w:
                res["any_line_hit_w%d" % w] = True
                if _is_class(f):
                    res["class_line_hit_w%d" % w] = True
        if _is_class(f) and dist <= PRIMARY_WINDOW and not res["best"]:
            res["best"] = "%s %s:%s (%+d lines)" % (f["rule"], f["file"], f["line"], f["line"] - min(lines, key=lambda n: abs(n - f["line"])))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", default=str(HERE / "targets.csv"))
    ap.add_argument("--work", default=str(HERE / "work"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--keep", action="store_true", help="keep each checkout instead of deleting it")
    args = ap.parse_args()

    out_path = HERE / "results.csv"
    done = set()
    if out_path.exists():
        done = {r["ghsa_id"] for r in csv.DictReader(open(out_path))}
        print("resuming: %d targets already recorded" % len(done))
    targets = [t for t in csv.DictReader(open(args.targets)) if t["ghsa_id"] not in done]
    if args.limit:
        targets = targets[:args.limit]
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)

    fields = ["ghsa_id", "cve_id", "ecosystem", "cwe", "cwe_label", "severity", "package", "owner", "repo",
              "fix_commit", "status", "secs", "scope_files", "repo_findings", "in_scope_findings",
              "class_file_hit", "any_file_hit", "style"] + \
             ["class_line_hit_w%d" % w for w in WINDOWS] + ["any_line_hit_w%d" % w for w in WINDOWS] + ["best", "note"]
    new = not out_path.exists()
    fh = open(out_path, "a", newline="")
    w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
    if new:
        w.writeheader()

    for i, t in enumerate(targets, 1):
        t0 = time.time()
        d = work / t["ghsa_id"]
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        row = dict(t)
        row["note"] = ""
        try:
            git(["init", "-q"], d)
            git(["remote", "add", "origin", t["clone_url"]], d)
            f = git(["fetch", "-q", "--depth", "2", "origin", t["fix_commit"]], d, timeout=600)
            if f.returncode:
                row["status"] = "fetch_failed"
                row["note"] = (f.stderr or "").strip().splitlines()[-1][:120] if f.stderr else ""
            else:
                parent = git(["rev-parse", "FETCH_HEAD^"], d).stdout.strip()
                if not parent:
                    row["status"] = "no_parent"
                else:
                    changed = changed_pre_image_lines(d, "FETCH_HEAD")
                    co = git(["checkout", "-q", parent], d, timeout=600)
                    if co.returncode:
                        row["status"] = "checkout_failed"
                        row["note"] = (co.stderr or "").strip()[:120]
                    else:
                        r = security.scan(d, use_external=False, limit=3000)
                        row.update(score(r["findings"], changed, int(t["cwe"])))
                        row["style"] = repo_style(d)
                        row["status"] = "scored" if row["scope_files"] else "no_scannable_file_in_fix"
        except subprocess.TimeoutExpired:
            row["status"] = "timeout"
        except Exception as e:
            row["status"] = "error"
            row["note"] = "%s: %s" % (type(e).__name__, e)[:120]
        row["secs"] = round(time.time() - t0, 1)
        w.writerow(row)
        fh.flush()
        if not args.keep:
            shutil.rmtree(d, ignore_errors=True)
        print("%3d/%d %-22s %-26s %s%s" % (i, len(targets), t["ghsa_id"], row["status"],
              "HIT " + row.get("best", "") if row.get("class_line_hit_w%d" % PRIMARY_WINDOW) else "", "  %ss" % row["secs"]))
    fh.close()
    print("\n-> %s" % out_path)


if __name__ == "__main__":
    main()
