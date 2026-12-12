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
