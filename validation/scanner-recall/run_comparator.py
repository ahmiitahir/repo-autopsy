"""Run one or more scanners over the same pre-fix repositories, scored by the same rules.

This answers the question the first recall run could not: is 18 of 247 bad, or is it what scanners
of this kind do? Every scanner sees the identical checkout of the identical commit and is scored by
the identical function in run_recall.py, so the only thing that differs between rows is the scanner.

    python run_comparator.py --scanners semgrep                     # all targets, one comparator
    python run_comparator.py --scanners semgrep,repo-autopsy        # both on the same trees
    python run_comparator.py --scanners semgrep --limit 5 --work ~/recall_work

Writes results_<scanner>.csv next to this file, appending as it goes, skipping targets already
recorded for that scanner, so it is safe to stop and resume. The original results.csv is never
touched. Scanner versions and exact commands go to scanner_meta.json.

Needs network and git, plus whichever scanners are named on the command line. Install semgrep with
    pip install semgrep
and run it once on any folder first, so the rule pack is cached before the timed run.
"""
import argparse
import collections
import csv
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_recall import (CLASS_RULES, PRIMARY_WINDOW, SCANNED_EXT, WINDOWS,  # noqa: E402
                        changed_pre_image_lines, git, repo_style, score)
from scanners import PYTHON_ONLY, SCANNERS                                   # noqa: E402

FIELDS = ["scanner", "ghsa_id", "cve_id", "ecosystem", "cwe", "cwe_label", "severity", "package",
          "owner", "repo", "fix_commit", "status", "secs", "scope_files", "repo_findings",
          "in_scope_findings", "class_file_hit", "any_file_hit", "style"] + \
         ["class_line_hit_w%d" % w for w in WINDOWS] + \
         ["any_line_hit_w%d" % w for w in WINDOWS] + ["best", "note"]


def finding_detail(findings, changed, cwe):
    """Per-rule counts, and every in-scope finding with its distance to a changed line.

    The counts answer "which rules produce the volume"; the in-scope list answers "which rules land
    on the right line under the wrong class label". Neither question can be answered from the
    results CSV, which keeps only totals, and the checkouts are deleted after each target.

    Distances are computed exactly as score() computes them, so a record here and a hit there cannot
    disagree.
    """
    scope = {p: ls for p, ls in (changed or {}).items() if Path(p).suffix in SCANNED_EXT}
    cls = set(CLASS_RULES.get(cwe, []))
    rule_counts = collections.Counter(f["rule"] for f in findings)
    in_scope = []
    for f in findings:
        lines = scope.get(f["file"])
        if lines is None:
            continue
        dist = min((abs(f["line"] - n) for n in lines), default=None) if f.get("line") else None
        in_scope.append({"file": f["file"], "line": f.get("line") or 0, "rule": f["rule"],
                         "declared_cwes": sorted(f.get("cwes", ())),
                         "dist": dist,
                         "class_match": bool(f["rule"] in cls or cwe in f.get("cwes", ()))})
    return {"rule_counts": dict(rule_counts), "in_scope": in_scope}


def out_path(scanner):
    return HERE / ("results_%s.csv" % scanner)


def already_done(scanner):
    p = out_path(scanner)
    if not p.exists():
        return set()
    with open(p, newline="", encoding="utf-8") as fh:
        return {r["ghsa_id"] for r in csv.DictReader(fh)}


def open_writer(scanner):
    p = out_path(scanner)
    new = not p.exists()
    fh = open(p, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
    if new:
        w.writeheader()
    return fh, w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scanners", default="semgrep",
                    help="comma-separated: " + ", ".join(sorted(SCANNERS)))
    ap.add_argument("--targets", default=str(HERE / "targets.csv"))
    ap.add_argument("--work", default=str(HERE / "work"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ecosystem", default="", help="restrict to pip or npm")
    ap.add_argument("--scan-timeout", type=int, default=900)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--dump-findings", action="store_true",
                    help="also write findings_<scanner>.jsonl: per-rule counts and every "
                         "in-scope finding with its distance. Needed to diagnose noise and "
                         "mislabelling; the CSV keeps only totals.")
    args = ap.parse_args()

    names = [s.strip() for s in args.scanners.split(",") if s.strip()]
    unknown = [n for n in names if n not in SCANNERS]
    if unknown:
        sys.exit("unknown scanner(s): %s; known: %s" % (", ".join(unknown), ", ".join(sorted(SCANNERS))))

    # Preflight. A scanner that is named but not installed would otherwise be recorded as a
    # scan_error on every target, and a scan_error counts as a miss in the primary analysis, so an
    # uninstalled tool would quietly score zero instead of failing loudly. Found the hard way.
    missing = [n for n in names if n != "repo-autopsy" and shutil.which(n) is None]
    if missing:
        sys.exit("not on PATH: %s\n"
                 "Install it, or append its venv's bin directory to PATH for this run, e.g.\n"
                 "    PATH=\"$PATH:$HOME/sgenv/bin\" python3 run_comparator.py --scanners semgrep\n"
                 "(append, not prepend: a venv's bin also holds python3, and prepending would run\n"
                 "this script under that interpreter instead of the active one.)\n"
                 "Refusing to run: every target would be recorded as a failure, and a failure counts\n"
                 "as a miss." % ", ".join(missing))

    with open(args.targets, newline="", encoding="utf-8") as fh:
        targets = list(csv.DictReader(fh))
    if args.ecosystem:
        targets = [t for t in targets if t["ecosystem"] == args.ecosystem]
    done = {n: already_done(n) for n in names}
    for n in names:
        if done[n]:
            print("%s: %d targets already recorded" % (n, len(done[n])))
    todo = [t for t in targets if any(t["ghsa_id"] not in done[n] for n in names)]
    if args.limit:
        todo = todo[:args.limit]
    print("%d targets to process for %s\n" % (len(todo), ", ".join(names)))

    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    handles = {n: open_writer(n) for n in names}
    dumps = {n: open(HERE / ("findings_%s.jsonl" % n), "a", encoding="utf-8")
             for n in names} if args.dump_findings else {}
    meta = {}
    meta_path = HERE / "scanner_meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))

    for i, t in enumerate(todo, 1):
        wanted = [n for n in names if t["ghsa_id"] not in done[n]]
        d = work / t["ghsa_id"]
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        base, changed, style = {}, None, ""
        try:
            git(["init", "-q"], d)
            git(["remote", "add", "origin", t["clone_url"]], d)
            f = git(["fetch", "-q", "--depth", "2", "origin", t["fix_commit"]], d, timeout=600)
            if f.returncode:
                base = {"status": "fetch_failed",
                        "note": (f.stderr or "").strip().splitlines()[-1][:120] if f.stderr else ""}
            else:
                parent = git(["rev-parse", "FETCH_HEAD^"], d).stdout.strip()
                if not parent:
                    base = {"status": "no_parent"}
                else:
                    changed = changed_pre_image_lines(d, "FETCH_HEAD")
                    co = git(["checkout", "-q", parent], d, timeout=600)
                    if co.returncode:
                        base = {"status": "checkout_failed", "note": (co.stderr or "").strip()[:120]}
                    else:
                        style = repo_style(d)
        except subprocess.TimeoutExpired:
            base = {"status": "timeout"}
        except Exception as e:
            base = {"status": "error", "note": ("%s: %s" % (type(e).__name__, e))[:120]}

        for n in wanted:
            t0 = time.time()
            row = dict(t)
            row["scanner"] = n
            row["note"] = base.get("note", "")
            row["style"] = style
            if base.get("status"):
                row["status"] = base["status"]
            elif n in PYTHON_ONLY and t["ecosystem"] != "pip":
                row["status"] = "scanner_not_applicable"
            else:
                try:
                    findings, m = SCANNERS[n](d, class_rules=CLASS_RULES, limit=3000,
                                              timeout=args.scan_timeout)
                    meta.setdefault(n, m)
                    row.update(score(findings, changed, int(t["cwe"])))
                    row["status"] = "scored" if row["scope_files"] else "no_scannable_file_in_fix"
                    if n in dumps:
                        rec = {"ghsa_id": t["ghsa_id"], "scanner": n, "cwe": int(t["cwe"]),
                               "ecosystem": t["ecosystem"], "package": t["package"],
                               "total_findings": len(findings)}
                        rec.update(finding_detail(findings, changed, int(t["cwe"])))
                        dumps[n].write(json.dumps(rec) + "\n")
                        dumps[n].flush()
                except subprocess.TimeoutExpired:
                    row["status"] = "scan_timeout"
                except Exception as e:
                    row["status"] = "scan_error"
                    row["note"] = ("%s: %s" % (type(e).__name__, e))[:200]
            row["secs"] = round(time.time() - t0, 1)
            fh_out, w = handles[n]
            w.writerow(row)
            fh_out.flush()
            hit = row.get("class_line_hit_w%d" % PRIMARY_WINDOW)
            print("%3d/%d %-12s %-22s %-26s %s%ss" % (
                i, len(todo), n, t["ghsa_id"], row["status"],
                ("HIT " + str(row.get("best", "")) + "  ") if hit else "", row["secs"]))

        if not args.keep:
            shutil.rmtree(d, ignore_errors=True)

    for fh_out, _ in handles.values():
        fh_out.close()
    for fh_d in dumps.values():
        fh_d.close()
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    for n in names:
        print("-> %s" % out_path(n))
        if n in dumps:
            print("-> %s" % (HERE / ("findings_%s.jsonl" % n)))
    print("-> %s" % meta_path)


if __name__ == "__main__":
    main()
