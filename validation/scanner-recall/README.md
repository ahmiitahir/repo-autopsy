# Scanner recall study

Does `repo-autopsy-mcp` find real vulnerabilities? Everything measured before this says how often it
speaks when it should stay quiet. This measures the other direction, using vulnerabilities somebody else
found, in the code as it stood before the fix.

Read `PREREGISTRATION_scanner_recall.md` first. It fixes the target list, the CWE-to-rule mapping, the
primary outcome and the scoring before any data exists.

## Running it

Needs network, git and Python 3.10 or newer. The scanner must stay at the version named in the
preregistration until the run is scored.

    cd validation/scanner-recall

    # 1. Build the target list from GitHub's advisory database. Commit targets.csv before step 2.
    python fetch_targets.py                       # 60 API requests an hour unauthenticated
    GITHUB_TOKEN=$(gh auth token) python fetch_targets.py    # if you have the gh CLI, far fewer limits

    # 2. Fetch each fixing commit, check out its parent, scan the vulnerable state, score it.
    python run_recall.py                          # resumable; re-run to continue after a stop
    python run_recall.py --limit 5                # try a few first
    python run_recall.py --keep                   # keep the checkouts to inspect a hit by hand

    # 3. Score it exactly as preregistered. Run once.
    python analyze_recall.py

Step 2 clones each repository at depth 2 into `work/` and deletes it again unless you pass `--keep`, so
disk use stays small. Expect a few minutes for a handful of targets and roughly an hour for a couple of
hundred, most of it waiting on git.

## What comes out

- `targets.csv`, `fetch_funnel.json` — the target list and how it was reduced
- `results.csv` — one row per target, every outcome flag, and the matching finding where there is one
- `analysis.md` — the funnel, the primary outcome, the window sensitivity, a breakdown by class and
  ecosystem, and every hit listed so each one can be checked by hand

## A word on what to expect

A low number is the expected outcome. A single-file pattern scanner cannot see most real vulnerabilities:
many are logic flaws, many live in a dependency, many are fixed in a template or a configuration file, and
many need the call graph. The figure is a floor on recall and an honest counterweight to the precision
result, which on its own flatters any scanner that has been made quiet.

Check the hits by hand before quoting the number. A finding within ten lines of a changed line can be a
coincidence in a file that carries several findings; the window-0 row in the analysis bounds that.

## Comparator (Addendum 2)

The 7% figure means little alone, so the same corpus is scanned by other tools and scored by the same
function. Semgrep is the headline comparator, Bandit a Python-only second opinion.

    pip install semgrep
    semgrep scan --config p/security-audit --metrics=off .    # once, anywhere, to cache the rule pack

    python3 test_comparator.py                                # 33 checks, no network, no scanner needed
    python3 run_comparator.py --scanners semgrep --limit 5 --work ~/recall_work
    python3 run_comparator.py --scanners semgrep --work ~/recall_work
    python3 compare_recall.py

`run_comparator.py` writes `results_<scanner>.csv` and never touches `results.csv`. It fetches each target
once and runs every named scanner on that same checkout, so the tree cannot differ between scanners. It
resumes, so it is safe to stop it. Scanner versions and command lines land in `scanner_meta.json`.

`compare_recall.py` prints each scanner's recall on the shared denominator with Wilson intervals, the paired
2x2 table, an exact two-sided McNemar test, the findings-per-hit ratio, and per-CWE and per-ecosystem
breakdowns. Run it on `results.csv` alone and it says there is nothing to compare yet.

Keep the work directory on ext4 (`--work ~/recall_work`), not under `/mnt/d`, or each target takes minutes
instead of seconds.

## Diagnosing the noise and the mislabelling (Addendum 3)

The comparator left two things to fix and the first run recorded neither: which rules produce the finding
volume, and which rules land on a changed line under a label the CWE mapping rejects. The CSV keeps totals
only, and each checkout is deleted after scoring, so both need a re-run with the dump switched on.

    python3 run_comparator.py --scanners repo-autopsy,semgrep --dump-findings --work ~/recall_work
    python3 analyze_findings.py

That writes `findings_<scanner>.jsonl`: per-rule counts for every target, plus every finding in a file the
fix touched with its distance to the nearest changed line. Running `repo-autopsy` through this harness also
reproduces `results.csv` into `results_repo-autopsy.csv`, which is a free replication check on the first
run: the two should agree target for target.

**Before changing any mapping, read Addendum 3 of the preregistration.** The candidate table that
`analyze_findings.py` prints is a diagnosis. Adding rules to `CLASS_RULES` because that table shows they
would convert misses into hits is tuning the measure against the measured, and the addendum sets out the
only two routes under which the mapping may change.
