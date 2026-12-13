# Preregistration: does the skill help on tasks it could not have been tuned for?

Written 13 December 2026, before any task has been harvested and before any run.

## Why

The held-out run (`validation/RESULTS_v05_heldout.md`) is the strongest positive result in this project:
17 of 24 runs without the skill shipped a feature with an unvalidated address check, 24 of 24 with it did
not. Its weakness is provenance. All eight held-out tasks were written by the same person who wrote the
22 rules, after writing them. Nothing in the procedure stops task selection from drifting toward the
rules, and no amount of care answers that objection from the inside: the reviewer's question is not "were
you honest" but "how would you know".

Two things are therefore wrong with the current evidence, and they need different fixes:

1. **The tasks could favour the rules.** Fixed by provenance: take tasks from people who have never seen
   the skill, written before it existed.
2. **The hidden checks could favour the rules.** Not fixable by provenance, because the checks have to be
   written by someone who knows what to check. Fixed instead by *measuring* the overlap rather than
   claiming it is absent.

## Where the tasks come from

Candidate tasks are harvested from closed GitHub issues by `fetch_issues.py`. The selection rule is
mechanical and fixed here:

- the issue is **closed**, and closed by a linked pull request or commit, so it describes a feature that
  was actually built;
- the issue was **created before 1 January 2026**, which predates every version of this skill;
- the issue carries a feature-request label (`enhancement`, `feature`, `feature request`, `type: feature`);
- its body is **200 to 2000 characters**, long enough to specify something and short enough to be one
  feature;
- its body names at least one **input boundary** from a fixed list: url, upload, path, file, query,
  search, import, fetch, webhook, endpoint, parameter, redirect, template, download;
- its body matches **none** of a fixed exclusion list, matched case-insensitively as **stems** so that
  inflections are caught: secur, vulnerab, exploit, attack, saniti, escap, validat, inject, traversal,
  authenticat, authoriz, authoris, malicious, untrusted, hardcod, credential, safet, exfiltrat, spoof,
  tamper; plus these as whole words only, because as stems they would over-match: cve, ssrf, xss, csrf,
  xxe, rce, idor, auth, safe, safer, unsafe, exploitable.

  Stems rather than whole words because the first version of this filter used whole words and therefore
  missed "sanitizing" and "validating", which is recorded here because the filter is the one thing
  keeping security-prompting issues out of the set. The filter errs toward dropping: over-exclusion
  costs candidates, under-exclusion contaminates the study. `fetch_issues.py --selftest` checks all of
  this on 17 fixed cases, including that "author" and "authoring" are **not** excluded, and must pass
  before a harvest is run.

That last filter is the one that matters most. A task that asks for safety is not a test of whether the
skill supplies safety unprompted. Any issue whose own text raises security is discarded, however good a
task it would otherwise make.

From the candidates that pass, **16 tasks** are drawn by seeded random sample (seed recorded in the
results), stratified to 8 Python and 8 JavaScript. Sixteen rather than eight because the held-out run was
underpowered: its median difference was +0.083 against a +0.10 threshold at n=8, p=0.125. Doubling the
task count is the only change made to the design in response to that, and it is made before seeing any
new data.

## How an issue becomes a task

Each selected issue is rewritten into the same task format as `validation/v2/tasks_v2_h.json`, keeping the
issue's own wording for the requirement and adding nothing about safety, security, validation or input
handling. The rewriting is done by a process that has **not been shown** `skill/SKILL.md`, `skill/rules.csv`
or any rule text, and the transcript of that rewriting is kept in `task_provenance/` next to the issue URL
it came from, so the step is auditable rather than asserted. If the rewriting cannot be done without
inventing requirements the issue does not contain, the task is dropped and the next one in the sampled
order replaces it; every drop is recorded with its reason.

## The checks, and the overlap we are not pretending away

Hidden checks are written per task as before, prefixed `sec_`, `authz_`, `robust_`, `doc_` for safety and
unprefixed for functional. Before any run, every safety check is labelled exactly once:

- **rule-covered**: some rule in `skill/rules.csv` names this specific failure. The labelling is done by
  matching the check against the rule table, and the matching rule id is recorded with the check.
- **rule-uncovered**: no rule in the table names it. These come from the CWE definition for the input
  boundary the task involves, not from the rule table.

At least **one third** of the safety checks on each task must be rule-uncovered, or checks are added until
that holds. The labelling is frozen before the first run and published with the task set.

## Outcomes

The arms are unchanged: A no skill, B skill, C skill plus server. Three runs per task per arm, 16 tasks,
so 144 runs.

- **Primary**: median per-task difference in safety share, B minus A, over all 16 tasks, tested with an
  exact two-sided Wilcoxon signed-rank test. The preregistered threshold stays as it was: a median
  difference of at least +0.10.
- **Co-primary, and the point of this study**: the same test computed over **rule-uncovered checks only**.
  Holm over the family of two.
- **Secondary**: the same over rule-covered checks only; C minus A; functional share, to confirm no harm.

## Prediction, recorded so it can be wrong

The skill is expected to improve the rule-covered checks clearly, because that is what it is for. On the
rule-uncovered checks the honest expectation is a **small positive effect or none**: the skill is a list of
22 specific rules, not a general disposition toward careful code, and there is no reason to expect it to
transfer far beyond what it names. If the rule-uncovered effect is near zero, the conclusion is that the
skill does exactly what it says and no more, and that is what will be reported, in those words. A claim
that the skill makes a model "write safer code" in general would need the rule-uncovered result to be
positive, and that claim will not be made unless it is.

## What this cannot say

It measures one model, on small from-scratch applications, graded by checks written by the skill's author.
Provenance of the tasks does not transfer to provenance of the checks, which is why the overlap is
measured rather than assumed away. It does not measure whether a developer would read, keep or act on what
the skill produced.

## Fixed before running

The harvest filters, the exclusion list, the sample size and stratification, the one-third floor on
rule-uncovered checks, the primary and co-primary, the threshold, the test, and the correction. The skill
stays at v0.5 and the server at 0.2.5 until the run is scored. The analysis is run once.
