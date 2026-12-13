"""Compare scanners on the same targets. Paired, exact, no dependencies beyond the standard library.

    python3 compare_recall.py                                  # every results_*.csv plus results.csv
    python3 compare_recall.py --files results.csv results_semgrep.csv

Prints each scanner's recall on the shared denominator, the paired 2x2 table, an exact two-sided
McNemar test, and the findings-per-hit ratio. Scoring and denominator rules are fixed in
PREREGISTRATION_scanner_recall.md Addendum 2; nothing here is decided after seeing the numbers.
"""
import argparse
import csv
import glob
import math
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIMARY = "class_line_hit_w10"
MAPPING_FREE = "any_line_hit_w10"
# A target the git stage could not deliver is outside every scanner's denominator.
STAGE_FAILED = {"fetch_failed", "no_parent", "checkout_failed", "timeout", "error", ""}
# A scanner that could not finish did not find the bug: a miss in the primary, excluded in sensitivity.
SCANNER_FAILED = {"scan_timeout", "scan_error"}


def truthy(v):
    return str(v).strip().lower() in ("true", "1", "yes")


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return None, {}
    name = rows[0].get("scanner") if rows and rows[0].get("scanner") else Path(path).stem
    if name == "results":
        name = "repo-autopsy"
    return name, {r["ghsa_id"]: r for r in rows}


def exact_mcnemar(b, c):
    """Two-sided exact McNemar on the discordant pairs. b, c are the off-diagonal counts."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, 2 * tail)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="*", default=None)
    ap.add_argument("--metric", default=PRIMARY, choices=[PRIMARY, MAPPING_FREE])
    args = ap.parse_args()

    paths = args.files or sorted(set(glob.glob(str(HERE / "results_*.csv"))) | {str(HERE / "results.csv")})
    paths = [p for p in paths if Path(p).exists() and "first5" not in p]
    data = {}
    for p in paths:
        name, rows = load(p)
        if name is None:
            print("%-14s %s  (empty, skipped)" % ("-", Path(p).name))
            continue
        data[name] = rows
        print("%-14s %s  (%d rows)" % (name, Path(p).name, len(rows)))
    if len(data) < 2:
        print("\nOnly one scanner present; run run_comparator.py before comparing.")
        return

    names = list(data)
    shared = set.intersection(*[set(r) for r in data.values()])
    usable = {g for g in shared
              if all(data[n][g].get("status") not in STAGE_FAILED for n in names)}
    print("\ntargets present for every scanner: %d" % len(shared))
    print("of those, the git stage delivered for every scanner: %d  <- the shared denominator"
          % len(usable))

    def hit(n, g, metric, strict=True):
        r = data[n][g]
        if r.get("status") in SCANNER_FAILED:
            return False if strict else None
        if r.get("status") == "scanner_not_applicable":
            return None
        return truthy(r.get(metric, ""))

    for metric in (PRIMARY, MAPPING_FREE):
        print("\n=== %s ===" % metric)
        for n in names:
            vals = [hit(n, g, metric) for g in sorted(usable)]
            inc = [v for v in vals if v is not None]
            k = sum(1 for v in inc if v)
            lo, hi = wilson(k, len(inc))
            print("  %-14s %3d / %-3d = %5.1f%%   95%% CI %.1f-%.1f%%"
                  % (n, k, len(inc), 100 * k / max(len(inc), 1), 100 * lo, 100 * hi))

        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b_ = names[i], names[j]
                pairs = [(hit(a, g, metric), hit(b_, g, metric)) for g in sorted(usable)]
                pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
                both = sum(1 for x, y in pairs if x and y)
                only_a = sum(1 for x, y in pairs if x and not y)
                only_b = sum(1 for x, y in pairs if y and not x)
                neither = sum(1 for x, y in pairs if not x and not y)
                p = exact_mcnemar(only_a, only_b)
                print("\n  %s vs %s  (n=%d paired)" % (a, b_, len(pairs)))
                print("    both %d | only %s %d | only %s %d | neither %d"
                      % (both, a, only_a, b_, only_b, neither))
                print("    exact McNemar (two-sided) p = %.4f" % p)

    print("\n=== cost of the findings ===")
    for n in names:
        tot = sum(int(data[n][g].get("repo_findings") or 0) for g in usable
                  if data[n][g].get("repo_findings"))
        k = sum(1 for g in usable if hit(n, g, PRIMARY))
        print("  %-14s %7d findings over the corpus, %d class hits -> %s per hit"
              % (n, tot, k, ("%.0f" % (tot / k)) if k else "no hits"))

    print("\n=== by CWE (%s) ===" % PRIMARY)
    per = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for g in usable:
        cwe = data[names[0]][g].get("cwe", "?")
        for n in names:
            h = hit(n, g, PRIMARY)
            if h is None:
                continue
            per[cwe][n][1] += 1
            per[cwe][n][0] += 1 if h else 0
    print("  %-7s %s" % ("CWE", "  ".join("%-14s" % n for n in names)))
    for cwe in sorted(per, key=lambda c: int(c) if str(c).isdigit() else 9999):
        cells = []
        for n in names:
            k, tot = per[cwe][n]
            cells.append("%-14s" % ("%d/%d" % (k, tot) if tot else "-"))
        print("  %-7s %s" % (cwe, "  ".join(cells)))

    print("\n=== by ecosystem (%s) ===" % PRIMARY)
    eco = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for g in usable:
        e = data[names[0]][g].get("ecosystem", "?")
        for n in names:
            h = hit(n, g, PRIMARY)
            if h is None:
                continue
            eco[e][n][1] += 1
            eco[e][n][0] += 1 if h else 0
    for e in sorted(eco):
        print("  %-6s %s" % (e, "  ".join("%s %d/%d" % (n, eco[e][n][0], eco[e][n][1]) for n in names)))

    print("\n=== statuses ===")
    for n in names:
        c = Counter(data[n][g].get("status") for g in shared)
        print("  %-14s %s" % (n, dict(c)))


if __name__ == "__main__":
    main()
