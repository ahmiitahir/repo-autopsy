"""Score the recall study exactly as preregistered. Run once, after run_recall.py.

    python analyze_recall.py            # reads results.csv, writes analysis.md
"""
import collections
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOWS = (0, 10, 25)
PRIMARY = 10
OK = "scored"
NO_FILE = "no_scannable_file_in_fix"


def tf(v):
    return str(v).strip().lower() in ("true", "1", "yes")


def main():
    rows = list(csv.DictReader(open(HERE / "results.csv")))
    out = []
    def p(s=""):
        print(s)
        out.append(s)

    status = collections.Counter(r["status"] for r in rows)
    # Preregistered denominator: targets we could place in the vulnerable state at all.
    scored = [r for r in rows if r["status"] in (OK, NO_FILE)]
    excluded = [r for r in rows if r["status"] not in (OK, NO_FILE)]
    n = len(scored)

    p("# Scanner recall against real vulnerabilities")
    p()
    p("Preregistered in `PREREGISTRATION_scanner_recall.md`. Scanner version 0.2.5, bandit and semgrep off.")
    p()
    p("## Funnel")
    p()
    p("| stage | count |")
    p("|---|---|")
    p("| targets in `targets.csv` | %d |" % len(rows))
    for k, v in sorted(status.items()):
        p("| %s | %d |" % (k.replace("_", " "), v))
    p("| **in the denominator** | **%d** |" % n)
    if excluded:
        p()
        p("Excluded (could not be placed in the vulnerable state): %s." %
          ", ".join("%d %s" % (v, k.replace('_', ' ')) for k, v in sorted(collections.Counter(r['status'] for r in excluded).items())))
    if not n:
        p()
        p("No target could be scored, so there is no result to report.")
        (HERE / "analysis.md").write_text("\n".join(out) + "\n")
        return

    nofile = sum(1 for r in scored if r["status"] == NO_FILE)
    p()
    p("## Primary outcome")
    p()
    hit = sum(1 for r in scored if tf(r["class_line_hit_w%d" % PRIMARY]))
    p("**Class-matched line hit: %d of %d (%.0f%%).** A finding from a rule that claims this vulnerability "
      "class, on a file the fix touched, within %d lines of a line the fix changed." % (hit, n, 100 * hit / n, PRIMARY))
    p()
    p("| outcome | count | share |")
    p("|---|---|---|")
    for label, key in (("class-matched line hit (primary)", "class_line_hit_w%d" % PRIMARY),
                       ("any-rule line hit", "any_line_hit_w%d" % PRIMARY),
                       ("class-matched file hit, any line", "class_file_hit"),
                       ("any finding on a fix-touched file", "any_file_hit")):
        c = sum(1 for r in scored if tf(r[key]))
        p("| %s | %d | %.0f%% |" % (label, c, 100 * c / n))
    c = sum(1 for r in scored if int(r["repo_findings"] or 0) > 0)
    p("| any finding anywhere in the repository | %d | %.0f%% |" % (c, 100 * c / n))
    p()
    p("Of the %d in the denominator, %d had a fix that touched no file the scanner reads; they count as "
      "misses above, as preregistered." % (n, nofile))

    p()
    p("## Sensitivity: the line window")
    p()
    p("| window | class-matched line hit | any-rule line hit |")
    p("|---|---|---|")
    for w in WINDOWS:
        a = sum(1 for r in scored if tf(r["class_line_hit_w%d" % w]))
        b = sum(1 for r in scored if tf(r["any_line_hit_w%d" % w]))
        p("| %d lines%s | %d (%.0f%%) | %d (%.0f%%) |" % (w, " (primary)" if w == PRIMARY else "", a, 100 * a / n, b, 100 * b / n))

    p()
    p("## By class")
    p()
    p("| CWE | class | targets | class-matched line hits |")
    p("|---|---|---|---|")
    by = collections.defaultdict(list)
    for r in scored:
        by[(r["cwe"], r["cwe_label"])].append(r)
    for (cwe, label), rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        h = sum(1 for r in rs if tf(r["class_line_hit_w%d" % PRIMARY]))
        p("| %s | %s | %d | %d |" % (cwe, label, len(rs), h))

    p()
    p("## By ecosystem")
    p()
    for eco in sorted({r["ecosystem"] for r in scored}):
        rs = [r for r in scored if r["ecosystem"] == eco]
        h = sum(1 for r in rs if tf(r["class_line_hit_w%d" % PRIMARY]))
        p("- %s: %d of %d (%.0f%%)" % (eco, h, len(rs), 100 * h / len(rs)))

    p()
    p("## Exploratory: application-style against library-style repositories")
    p()
    p("Added in Amendment 1 after 5 of 222 targets had been scored, all of one class. Exploratory, not the "
      "primary outcome. The label is computed from the tree: a repository counts as application-style when the "
      "scanned files import a web framework, so request objects exist in the code.")
    p()
    styles = sorted({(r.get("style") or "unlabelled") for r in scored})
    if styles == ["unlabelled"]:
        p("No target carries the label, so this split cannot be reported.")
    else:
        p("| style | targets | class-matched line hits | share |")
        p("|---|---|---|---|")
        for st in styles:
            rs = [r for r in scored if (r.get("style") or "unlabelled") == st]
            h = sum(1 for r in rs if tf(r["class_line_hit_w%d" % PRIMARY]))
            p("| %s | %d | %d | %.0f%% |" % (st, len(rs), h, 100 * h / len(rs) if rs else 0))

    p()
    p("## Noise context on this corpus")
    p()
    tot = sum(int(r["repo_findings"] or 0) for r in scored)
    insc = sum(int(r["in_scope_findings"] or 0) for r in scored)
    p("Across the %d repositories scanned, %d findings in total, %d of them on files a fix touched. "
      "A median of %.0f findings per repository." % (n, tot, insc,
      sorted(int(r["repo_findings"] or 0) for r in scored)[n // 2]))

    p()
    p("## Every hit, for checking")
    p()
    hits = [r for r in scored if tf(r["class_line_hit_w%d" % PRIMARY])]
    if hits:
        p("| advisory | CWE | repository | finding |")
        p("|---|---|---|---|")
        for r in sorted(hits, key=lambda r: r["ghsa_id"]):
            p("| %s | %s | %s/%s | %s |" % (r["ghsa_id"], r["cwe"], r["owner"], r["repo"], r["best"]))
    else:
        p("None.")

    p()
    p("## Reading")
    p()
    p("Write the reading here after looking at the numbers, and keep the preregistration's warning in view: "
      "a low figure is the expected outcome for a single-file pattern scanner and is a floor on recall, not a "
      "verdict on the tool. A finding is not a diagnosis, and the maintainers were not reading this tool's output.")

    (HERE / "analysis.md").write_text("\n".join(out) + "\n")
    print("\n-> analysis.md")


if __name__ == "__main__":
    main()
