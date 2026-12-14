"""Two questions the results CSV cannot answer, from findings_<scanner>.jsonl.

1. NOISE: which rules produce the volume. The comparator showed this scanner reaching Semgrep's
   recall with 1.7x the findings, so the volume is the one measured gap worth closing.
2. MISLABELLING: which rules land within the window of a changed line while carrying the wrong
   class label. Mapping-free recall was 37 of 246 against 18 class-matched, so 19 findings land in
   the right place and are not counted.

    python3 analyze_findings.py                       # every findings_*.jsonl
    python3 analyze_findings.py --window 10

READ THIS BEFORE CHANGING ANY MAPPING. The pairs under "candidate mapping additions" are a
diagnosis, not a licence. Adding a rule to CLASS_RULES because this table shows it would convert
misses into hits is tuning the measure against the measured, and it would make the recall figure
meaningless. Addendum 3 of PREREGISTRATION_scanner_recall.md sets out the only protocol under which
the mapping may change.
"""
import argparse
import collections
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def report(name, recs, window):
    print("\n" + "=" * 72)
    print("%s  (%d targets dumped)" % (name, len(recs)))
    print("=" * 72)

    counts = collections.Counter()
    for r in recs:
        counts.update(r.get("rule_counts", {}))
    total = sum(counts.values())
    print("\n--- noise: rules by findings produced (%d total) ---" % total)
    if not total:
        print("  no findings recorded")
    cum = 0
    for rule, n in counts.most_common():
        cum += n
        print("  %-34s %7d  %5.1f%%   cumulative %5.1f%%"
              % (rule, n, 100 * n / total, 100 * cum / total))

    hit_targets = {r["ghsa_id"] for r in recs
                   if any(f["class_match"] and f["dist"] is not None and f["dist"] <= window
                          for f in r.get("in_scope", []))}
    print("\n  class-matched hits at window %d: %d targets" % (window, len(hit_targets)))
    if hit_targets:
        print("  findings per hit: %.0f" % (total / len(hit_targets)))

    print("\n--- mislabelling: landed within %d lines, wrong class label ---" % window)
    pairs = collections.Counter()
    near_miss_targets = set()
    for r in recs:
        if r["ghsa_id"] in hit_targets:
            continue                      # already counted; nothing to recover here
        for f in r.get("in_scope", []):
            if f["dist"] is not None and f["dist"] <= window and not f["class_match"]:
                pairs[(r["cwe"], f["rule"])] += 1
                near_miss_targets.add((r["ghsa_id"], r["ecosystem"]))
    if not pairs:
        print("  none: every in-window finding already carries a matching class label")
    else:
        print("  %d targets would become hits if some label matched (%s)"
              % (len(near_miss_targets),
                 ", ".join("%s %d" % (e, sum(1 for _, x in near_miss_targets if x == e))
                           for e in sorted({x for _, x in near_miss_targets}))))
        print("\n  candidate mapping additions, by frequency:")
        print("  %-7s %-40s %s" % ("CWE", "rule that fired on the changed line", "targets"))
        for (cwe, rule), n in pairs.most_common(25):
            print("  %-7s %-40s %d" % (cwe, rule, n))
        print("\n  Diagnosis only. See Addendum 3 before changing CLASS_RULES.")

    far = [f["dist"] for r in recs for f in r.get("in_scope", [])
           if f["dist"] is not None and f["dist"] > window]
    print("\n--- in-scope findings outside the window: %d ---" % len(far))
    if far:
        far.sort()
        print("  nearest %s lines away; median %d" % (far[0], far[len(far) // 2]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", type=int, default=10)
    ap.add_argument("--files", nargs="*", default=None)
    args = ap.parse_args()
    paths = args.files or sorted(glob.glob(str(HERE / "findings_*.jsonl")))
    if not paths:
        print("no findings_*.jsonl found. Re-run with:\n"
              "  python3 run_comparator.py --scanners repo-autopsy,semgrep --dump-findings "
              "--work ~/recall_work")
        return
    for p in paths:
        recs = load(p)
        if not recs:
            print("%s is empty, skipped" % Path(p).name)
            continue
        report(Path(p).stem.replace("findings_", ""), recs, args.window)


if __name__ == "__main__":
    main()
