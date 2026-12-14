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

## Addendum 2 (13 December 2026, written before any comparator has been run)

**Disclosure first.** No comparator output exists. Semgrep is not installed on the machine that will run
this. The plumbing was exercised against a stub scanner and against synthetic hit columns to check that the
paths, CWE metadata and paired arithmetic are handled correctly (`test_comparator.py`, 33 checks); the
synthetic columns were random, carried no information about any real scanner, and were deleted. Everything
below is therefore fixed before a single real comparator finding has been seen.

**Why.** The first run produced 18 of 247, 7%. That number is uninterpretable on its own. It can mean the
scanner is weak, or that scanning for these classes at this precision is simply hard and 7% is ordinary.
Nothing in the study as it stands distinguishes those, and the difference changes what should be built next.
A comparator on the same corpus, scored by the same function, separates them.

**What is compared.** Semgrep is the headline comparator: it is the closest tool in kind, it is free, it
runs locally, and it covers both ecosystems. Bandit is recorded as a secondary, Python-only second opinion
and is **not** part of the headline claim; on npm targets it is recorded as `scanner_not_applicable` and
excluded, not counted as a miss.

- Semgrep rule pack: `p/security-audit`, the broadest free pack, chosen before seeing results and pinned in
  `scanners.py`. Not `--config auto`, which sends code to a remote service.
- Invocation, scanner versions and the exact command line are recorded in `scanner_meta.json` for every run.
- Every scanner sees the identical checkout of the identical parent commit, in the same process loop, so
  the tree cannot differ between scanners.

**Class matching, and the asymmetry in it.** A finding counts for a target's CWE class when the rule that
produced it declares that CWE. For comparators the declaration comes from the vendor's own rule metadata, so
we never choose which of their rules count. Our scanner declares no CWE metadata, so for it the mapping
remains the preregistered `CLASS_RULES` table, written by us. That asymmetry favours neither side in a way
we can predict, but it is real, and it is why two outcomes are reported:

- **primary for the comparison**: `any_line_hit_w10`, which is mapping-free. A scanner gets credit when any
  of its findings lands within 10 lines of a line the fix changed, whatever the rule is called. Both sides
  are treated identically under this metric.
- **secondary**: `class_line_hit_w10`, the original study's primary, which depends on the mappings above.

Reporting the mapping-free metric as primary here is a change from the first run, where `class_line_hit_w10`
was primary. The first run's primary is unchanged and still stands as the headline for the scanner on its
own; the swap applies only to the between-scanner comparison, and only because the mapping is asymmetric.

**Denominator.** A target enters the shared denominator when the git stage delivered a checkout for every
scanner being compared. Targets that failed to fetch, had no parent, failed checkout or timed out at the git
stage are outside every scanner's denominator, as before. A fix touching no scannable file stays a **miss**,
as in the first run. A scanner that crashes or times out on a target it was given is a **miss** in the
primary analysis, on the grounds that a scanner that cannot finish has not found the bug, and is reported
separately as a sensitivity analysis with those targets excluded.

**Test.** The outcomes are paired: the same targets, two scanners. The test is an **exact two-sided McNemar**
on the discordant pairs, implemented in `compare_recall.py` without external libraries and checked against
known values. One test per metric, two metrics, so two tests; Holm over that family of two. Per-CWE and
per-ecosystem breakdowns are **exploratory** and carry no correction.

**What this cannot say.** It compares recall on fixed vulnerabilities, not precision, and not usefulness. A
comparator that finds more real vulnerabilities while reporting far more findings has not been shown to be
better to use; the findings-per-hit ratio is reported for each scanner precisely so that this trade is
visible rather than hidden. Nothing here measures whether a developer acts on a finding.

**Prediction, recorded so it can be wrong.** Semgrep is expected to score higher than 7% on the
class-matched metric, because its rule set is larger and its taint analysis crosses functions, and the gap
is expected to be widest on SSRF and path traversal, where our rules require the value to trace to request
data. If Semgrep also scores near 7%, the right conclusion is that this class of tool does not find what
gets fixed in the wild, and that conclusion will be reported as the headline even though it is more
flattering to us than the alternative.

**Fixed before running.** The comparator, the rule pack, the primary metric for the comparison, the
denominator rules, the treatment of scanner failures, and the test. The scanner stays at 0.2.5. The analysis
is run once.

## Addendum 3 (14 December 2026, written after the comparator result)

**Disclosure first.** This is written knowing the comparator outcome: 18 of 246 for each tool, p = 1.00,
and mapping-free recall of 37 against 18 class-matched, which means 19 of this scanner's findings land
within the window of a changed line while carrying a label the CWE mapping does not accept. No per-rule
data exists yet; the harness recorded only totals and the checkouts are deleted. So the specific rules
behind those 19 are **not** known at the time of writing, and neither is which targets they would convert.

**Why an addendum is needed at all.** The obvious next move is to look at which rules fired on the right
line under the wrong label and add them to `CLASS_RULES`. That move, made on the strength of that table,
is tuning the measure against the measured: it converts misses into hits by redefining what counts, and it
would raise the headline figure without the scanner finding anything it did not find before. Done once it
is indefensible, and every recall figure in this project afterwards would deserve to be discarded. The
instrumentation added today (`--dump-findings`, `analyze_findings.py`) makes that move easy, which is
exactly why the protocol is fixed now, before the data it produces has been seen.

**The mapping may change only under one of these two routes.**

*Route A, definitional.* A rule is added to a CWE's row when the CWE's own definition covers what the rule
detects, judged from the CWE entry and the rule statement in `skill/rules.csv` alone, with the candidate
table not consulted. Each addition is recorded with the sentence from the CWE definition that justifies it,
before any recall figure is recomputed. Any addition that cannot be justified that way is not made, however
many targets it would convert. Recall under the amended mapping is then reported **beside** the original
figure, never in place of it, and the original stays the headline for the first run.

*Route B, split.* The 229 misses are split in half by a seed recorded before the split. Mapping work is
done against one half and recall is reported on the other, which the mapping work never sees. A figure from
Route B may replace the headline, because the half it is measured on was not used to produce it.

Route A is cheap and weak; Route B is expensive and strong. Either is acceptable. Choosing after seeing
which gives the better number is not, so the route is declared in the commit that changes the mapping,
before the recomputation runs.

**What is not restricted.** Reducing the number of findings a rule produces is not a mapping change and
needs no protocol here: it cannot convert a miss into a hit, and the comparator established the noise ratio
as the one dimension where this scanner is measurably behind. Work there is unconstrained, and recall is
recomputed afterwards to confirm it did not fall.

**Fixed before the dump is read.** The two routes, the requirement to declare which one is used, the rule
that Route A reports beside rather than instead, and the fact that a mapping change never retroactively
amends the first run's published figure.

## Addendum 4 (14 December 2026): a defect in the preregistered mapping

**Disclosure first, and it is the uncomfortable kind.** This was written after the findings dump existed
and after the candidate-mapping table had been read. The corrections below were prompted by noticing
unfamiliar rule names in that output. So the "blind to the candidate table" condition of Addendum 3's
Route A was **not** met, and the figures below are post-hoc. They are reported beside the published figure,
never in place of it.

**The defect.** `CLASS_RULES` named fifteen rule ids. **Six of them do not exist in the scanner** and
therefore could never match a finding:

| named in the mapping | the scanner's actual rule | CWE rows affected |
|---|---|---|
| `child-process` | `exec-interpolated` ("child_process exec with interpolated input") | 77, 78 |
| `dynamic-urllib` | `urlopen-dynamic` ("urlopen with a URL that is not fixed in the code") | 918 |
| `path-join-user` | `path-from-request` ("Path built from request data") | 22 |
| `path-traversal` | `path-from-request` | 22 |
| `jinja2-direct` | no counterpart exists | 79 |
| `sql-raw-execute` | no counterpart exists | 89 |

This is an implementation error in the instrument, not a judgement that could have gone either way: the
mapping referred to identifiers the software does not produce. It was invisible because a rule that never
matches looks exactly like a rule that matches nothing.

**What it cost.** Recomputed from `findings_repo-autopsy.jsonl` with only the fictitious ids replaced by
the rule each one named, and nothing else changed: **22 of 246 instead of 18**, all four additions being npm
command injection credited through `exec-interpolated`:

    GHSA-8x35-hph8-37hq  CWE-77  electerm
    GHSA-g4wm-2vf7-vfgr  CWE-77  simple-git
    GHSA-jq3q-62jc-fqq9  CWE-78  code-review-mcp-server
    GHSA-qm8w-vx34-5j9j  CWE-78  @nx/maven

Two of those four are targets Semgrep found and this scanner was recorded as missing, so part of the CWE-78
gap in the comparator was a mapping artifact rather than a detection difference.

**What it did not cost.** CWE-22 stays at 0 of 24: `path-from-request` exists but fired on no target in the
corpus, so the path-traversal zero is a real result and not an artifact. CWE-918 stays at 1 of 23:
`urlopen-dynamic` never landed within the window on an SSRF target. The two phantom entries with no
counterpart changed nothing.

**What this does to the comparator.** The comparator's preregistered primary was the **mapping-free**
metric, which does not depend on rule ids at all. That result is unaffected: 37 against 28, p = 0.108, no
significant difference. The class-matched secondary moves from 18-all to 22 against 18 in this scanner's
favour, and because that movement is post-hoc and favours us, it is reported as a disclosed correction and
**not** as a result. Anyone comparing the two tools should use the mapping-free figure.

**Status of the published numbers.** The first study's headline, 18 of 247, stands as published: it is what
the preregistered instrument produced, defect included. The 22 is recorded here as what a corrected
instrument produces on the same data, with the disclosure above attached to it. A corrected figure of
headline quality still requires Addendum 3's Route B, the sealed split, because only that route measures on
data the correction never touched.

**The code is corrected anyway.** Leaving a mapping that names nonexistent rules in place to protect a
number would be the worse error. `run_recall.py` and `fetch_targets.py` now carry the corrected table, so
every future run is measured correctly, and any run after this date is not comparable to the first run
without saying so.

**One further warning, from the same dump.** `format-string-log` produces 10,134 of 15,593 findings, 65% of
everything the scanner reports, and fires on half of all targets. It is consequently the top entry in the
candidate-mapping table for CWE-918, 77, 78, 22, 94 and 295. Those entries are coincidence: a rule dense
enough to fire on half the corpus will land near a changed line by chance. Adding it to any CWE row would
manufacture hits out of noise. It is in no row now and must stay in none.
