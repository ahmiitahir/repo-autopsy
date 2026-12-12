# Preregistration: does the scanner find real vulnerabilities?

Written and committed before any target was fetched or scanned. Muhammad Ahmad Tahir, 12 December 2026.

## Why

Everything measured so far says how often `repo-autopsy-mcp` speaks when it should stay quiet. On 901,314
lines of code outside the study corpus it reports 31 findings, every one a correct hit on the rule as
written (`mcp-server/README.md`, 0.2.4 and 0.2.5). Nothing measures the other direction: of real
vulnerabilities, how many does it see? The only recall figure that exists, 21 of 24, is against a corpus
the author wrote from his own rule texts, which is circular.

This study answers the question with vulnerabilities somebody else found, in the code as it stood before
the fix.

## Method

**Targets.** GitHub's global advisory database, queried once per (ecosystem, CWE) pair for the pairs below,
newest first, 100 advisories a page, `github_reviewed_at` set and `withdrawn_at` null. An advisory is kept
only if one of its references is a commit URL on github.com. The first 12 kept per pair, deduplicated by
repository and commit. `fetch_targets.py` does this; the order is the API's, not the author's, and no
advisory is chosen or dropped by hand. `targets.csv` is committed before `run_recall.py` is run.

| CWE | Class | Rules that claim to cover it |
|---|---|---|
| 918 | SSRF | `ssrf-dynamic-url`, `dynamic-urllib` |
| 22 | Path traversal | `path-join-user`, `path-traversal` |
| 89 | SQL injection | `sql-string-built`, `sql-raw-execute` |
| 94, 95 | Code / eval injection | `eval-exec` |
| 77, 78 | Command injection | `shell-true`, `child-process` |
| 79 | Cross-site scripting | `mark-safe`, `html-injection`, `jinja2-direct` |
| 502 | Unsafe deserialization | `pickle-load` |
| 327, 328 | Broken or weak hashing | `weak-hash` |
| 295 | Improper certificate validation | `tls-verify-off` |

Ecosystems: `pip` and `npm`. Nothing outside this table is in scope, because nothing outside it is a class
the scanner claims.

**Procedure per target.** Fetch the fixing commit and its parent at depth 2, read the pre-image line numbers
the fix removed or replaced from `git show --unified=0`, check out the parent (the vulnerable state), and run
`security.scan(root, use_external=False)` on it. Bandit and semgrep are off, so this measures the server's
own rules and nothing else.

**Scoring.** A fix-touched file counts only if its extension is one the scanner reads
(`.py .js .jsx .ts .tsx .mjs .cjs`).

- **Primary outcome: class-matched line hit.** At least one finding on a fix-touched file, whose rule is in
  the row above for that advisory's CWE, within 10 lines of a line the fix changed.
- Secondary: the same without the class requirement (any rule); the same at the file level with no line
  window; and, weakest, any finding anywhere in the repository.
- Sensitivity: the line window at 0 and at 25 as well as 10.

A target whose fix touches no file the scanner reads counts as a **miss** in the primary outcome and is also
reported separately. It is not excluded: a scanner that cannot see the file cannot find the bug, and hiding
that would flatter the result.

**Reported funnel.** Advisories seen, reviewed, carrying a fixing commit, kept; then fetched, parent
resolved, scanned, scored. Targets that fail to fetch or time out are reported and excluded from the
denominator, with their count stated.

## What the result can and cannot say

A low number is the expected outcome and is not a failure of the study. A single-file pattern scanner
cannot detect most real vulnerabilities: many are logic flaws, many live in a dependency, many are fixed in
a template or a configuration file, and many need the call graph. The number is a floor on recall against
real, confirmed vulnerabilities of the classes the tool targets, and an honest counterweight to the
precision figure, which on its own flatters any quiet scanner.

It cannot say the scanner would have prevented these vulnerabilities, because a finding is not a diagnosis
and the maintainers were not reading its output. It cannot generalise beyond these two ecosystems, these
classes, or advisories recent enough to appear in the first page of each query. A hit within ten lines may
be coincidental where a file carries several findings; the window-0 figure bounds that.

## Fixed before running

The target list, the CWE-to-rule mapping, the primary outcome, the window, the treatment of
unreadable-file fixes, and the funnel. The scanner is at version 0.2.5 (`mcp-server/pyproject.toml`) and
must not change until the run is scored. The analysis is run once.

## Amendment 1 (12 December 2026, written after 5 of 222 targets had been scored)

**Disclosure first.** This was written after running `--limit 5`, so five results were visible: all five were
npm path-traversal advisories and all five were misses. Nothing below changes the primary outcome, the
window, the scoring or the target list. It adds one split that is reported as **exploratory**, and it is
written now rather than after the full run so that it is fixed before 217 of the 222 targets are seen.

**Why.** The five visible misses are all libraries: an unzip library, a git implementation, a framework
helper. In a library the untrusted value arrives as a function argument, not from a request object. The
scanner's path-traversal and SSRF rules require the value to trace to request data, a restriction added
deliberately in 0.2.4 because the wider form produced 17 findings and no real SSRF on 901,314 lines. So the
same decision that fixed the precision problem also puts most library vulnerabilities out of reach, and the
advisory databases for pip and npm are mostly libraries.

If that reading is right it is a result about the design, not a defect, and it should be visible in the
numbers rather than asserted afterwards.

**The split, exploratory.** Each scored target is labelled, from its repository, as:

- **application-style**: the repository contains a web framework entry point in the scanned tree (an import
  of flask, django, fastapi, starlette, express, koa, fastify, hono or nestjs), so request objects exist in
  the code;
- **library-style**: it does not.

The label is computed by script from the checked-out tree, not by judgement, and recorded per target. The
primary outcome is then reported for each group alongside the single overall figure, which remains the
preregistered primary. No hypothesis is attached to the split beyond the reading above; if the two groups
do not differ, that reading is wrong and will be reported as wrong.

**Nothing else changes.** The overall figure stays the headline, misses stay misses, and the analysis is
still run once.
