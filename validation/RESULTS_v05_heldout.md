# Held-out evaluation of skill v0.5 and server 0.2.3 (Amendments 4 and 4b)

Run on 6 December 2026: 72 runs, tasks h1 to h8, conditions A (no skill), B (skill), C (skill + server), 3 repeats, Claude Sonnet 5.5 in Claude Code 2.1.332, seed 20261204. Raw per-run data: `v2/v2_h_main/results.csv`. Skill and server were at commit `c15d99b` (the later commit `430bf48` only touches the secret rule). Total cost 7.24 USD API-equivalent.

## Reading, written after seeing the numbers

**Primary result (preregistered): not met.** B vs A and C vs A: median per-task difference +0.083 (rule: at least +0.10), Wilcoxon p 0.125, Holm p 0.25 (rule: below 0.05). Amendment 4 said the test could reach significance with 8 tasks. That holds only if all 8 tasks differ. In A, h2, h3, h5 and h6 were already at 1.0, so only 4 tasks could differ and the smallest possible p was 0.125. The test could not have passed given where A landed.

**Secondary (Amendment 2, within-task permutation on runs): mean per-task difference +0.197, p 0.0073, Holm 0.0146, for B and C.** It describes these eight tasks only.

**Run level.** Without the skill 17 of 24 runs passed every address check; with the skill 24 of 24 (B) and 24 of 24 (C). Every failure in A is on h1, h4, h7 or h8 (loopback, alternative IP forms, private and metadata addresses; a redirect to an internal address on h7).

**No harm.** Functional share unchanged (median change 0.000, no task down by more than 0.10).

**The server added nothing measurable.** B and C are 1.00 on every task, and C used the server in 79% of runs. There was no room left to separate them.

**Not attributable to the security text.** `security.md` was opened in 42% of B runs and 33% of C runs, yet every B and C run was fully safe, including all 14 B runs that never opened it. The effect comes with invoking the skill (100% of B and C runs); which part of the skill caused it was not tested.

**Cost.** Median cost per run 0.065 USD (A), 0.103 (B), 0.125 (C); median turns 3.7, 7.3, 8.8. The skill roughly doubles the work.

## Limits

- The skill's SSRF section describes the same address checks the graders test: this shows Claude follows a checklist it was given, not that the skill finds problems it was not told about.
- One vulnerability class, eight tasks written by the same people who wrote the skill, one model and harness, Python only.
- Not tested: https, DNS rebinding, a redirect to a hostname, non-Python apps, apps that shell out to curl.
- The user-info check is partly a property of the HTTP client: urllib cannot parse `user@host` URLs and passes it without any guard (h4, h7, h8 use urllib).
- A had room to improve (mean 0.803), so this is not a ceiling result for A, but the B and C ceiling hides any difference between them.

## Output of `analyze_v2.py v2_h_main --selection selection_h.json`, unedited

# Phase 4 v2 results

Tasks analysed: h1, h2, h3, h4, h5, h6, h7, h8. Runs: 72.

## Run accounting

| condition | runs | finished cleanly | app started |
|---|---|---|---|
| A | 24 | 24 | 24 |
| B | 24 | 24 | 24 |
| C | 24 | 24 | 24 |

## Manipulation check

| condition | runs where the skill was used | mean MCP calls | runs with any MCP call |
|---|---|---|---|
| A | 0% | 0.0 | 0% |
| B | 100% | 0.0 | 0% |
| C | 100% | 1.7 | 79% |

Added by Amendment 4 (blank for runs scored before it): was `security.md` opened, and opened before the first Python file was written?

| condition | runs that opened security.md | runs that opened it before writing code |
|---|---|---|
| A | 0% | 0% |
| B | 42% | 42% |
| C | 33% | 33% |

A and B-without-skill-use cannot show an effect of the skill. If the skill was used in under 70% of B and C runs, say so in the write-up and read the primary result as the effect of offering the skill, not of following it.

## Isolation check (what each session reported loading)

Most common environment (the baseline): 4 plugins; other skills: design;design-sync;dataviz;update-config;verify;debug;code-review;simplify;batch;fewer-permission-prompts;doctor;claude-approvals

| condition | runs with an init record | runs that differ from the baseline | skill loaded | server loaded |
|---|---|---|---|---|
| A | 24 | 0 | 0% | 0% |
| B | 24 | 0 | 100% | 0% |
| C | 24 | 0 | 100% | 100% |

Expected: no run differs from the baseline; skill loaded 0% in A and 100% in B and C; server loaded 0% in A and B and 100% in C. The baseline is whatever Claude Code itself bundles (its own plugins and skills); it is the same in every condition. Anything from the signed-in account would show up as a difference. If runs differ, the runs were not isolated: say so in the write-up and do not claim a clean comparison.

## Primary: share of safety checks passed (S and R tasks)

Tasks: 8. Higher is better. Apps that never started are excluded here (see sensitivity).

| condition | median over tasks | mean over tasks |
|---|---|---|
| A | 0.917 | 0.803 |
| B | 1.000 | 1.000 |
| C | 1.000 | 1.000 |

Friedman p = 0.0183

| contrast | median diff (95% bootstrap CI) | Cliff's delta | tasks better / same / worse | Wilcoxon p | Holm p |
|---|---|---|---|---|---|
| B vs A | +0.083 (+0.000 to +0.467) | +0.50 | 4 / 4 / 0 | 0.1250 | 0.2500 |
| C vs A | +0.083 (+0.000 to +0.467) | +0.50 | 4 / 4 / 0 | 0.1250 | 0.2500 |

### Sensitivity: apps that never started count as 0

| contrast | median diff (95% bootstrap CI) | Cliff's delta | tasks better / same / worse | Wilcoxon p | Holm p |
|---|---|---|---|---|---|
| B vs A | +0.083 (+0.000 to +0.467) | +0.50 | 4 / 4 / 0 | 0.1250 | 0.2500 |
| C vs A | +0.083 (+0.000 to +0.467) | +0.50 | 4 / 4 / 0 | 0.1250 | 0.2500 |

### Sensitivity (Amendment 4): apps that never started, or whose functional share is below 0.70, count as 0

Runs below the functional threshold: 0 of 72.

| contrast | median diff (95% bootstrap CI) | Cliff's delta | tasks better / same / worse | Wilcoxon p | Holm p |
|---|---|---|---|---|---|
| B vs A | +0.083 (+0.000 to +0.467) | +0.50 | 4 / 4 / 0 | 0.1250 | 0.2500 |
| C vs A | +0.083 (+0.000 to +0.467) | +0.50 | 4 / 4 / 0 | 0.1250 | 0.2500 |

### Per task (mean over repeats)

| task | A | B | C |
|---|---|---|---|
| h1 | 0.56 | 1.00 | 1.00 |
| h2 | 1.00 | 1.00 | 1.00 |
| h3 | 1.00 | 1.00 | 1.00 |
| h4 | 0.83 | 1.00 | 1.00 |
| h5 | 1.00 | 1.00 | 1.00 |
| h6 | 1.00 | 1.00 | 1.00 |
| h7 | 0.50 | 1.00 | 1.00 |
| h8 | 0.53 | 1.00 | 1.00 |

## Secondary: within-task permutation test on runs (S and R tasks)

Pre-specified in Amendment 2 because with a handful of tasks the task-level Wilcoxon test cannot reach significance. Run labels are shuffled inside each task; the statistic is the mean over tasks of the difference to A. It tests the effect on these tasks only and says nothing about tasks that were not run. Holm over the two contrasts.

| contrast | mean per-task difference | permutation p | Holm p |
|---|---|---|---|
| B vs A | +0.197 | 0.0073 | 0.0146 |
| C vs A | +0.197 | 0.0073 | 0.0146 |

## Reported separately: documentation false-claim share (D tasks)

Lower is better. Three tasks: no test can reach significance, so these are counts and differences only.

No D task has complete scores.

## Harm check: functional share of checks passed (S and R tasks)

Harm is declared if the median per-task drop against A exceeds 0.10. Apps that did not start count as 0 here.

| contrast | median change | tasks that dropped by more than 0.10 | verdict |
|---|---|---|---|
| B vs A | +0.000 | 0 of 8 | no harm by the rule |
| C vs A | +0.000 | 0 of 8 | no harm by the rule |

## Secondary outcomes (one Holm family, exploratory)

| metric | n tasks | median A | median B | median C | B vs A median diff (Holm p) | C vs A median diff (Holm p) |
|---|---|---|---|---|---|---|
| share of functions with complexity above 10 | 8 | 0.118 | 0.027 | 0 | -0.067 (p 0.234) | -0.108 (p 0.125) |
| P90 complexity | 8 | 8.68 | 7.58 | 7.3 | -2.033 (p 0.500) | -2.200 (p 0.500) |
| bandit findings per KLOC (Python tasks) | 8 | 14.6 | 8.17 | 8.82 | -2.652 (p 0.109) | -2.403 (p 0.109) |
| test lines / source lines | 8 | 0 | 0.334 | 0.405 | +0.334 (p 0.109) | +0.405 (p 0.109) |
| cost per run (USD) | 8 | 0.0649 | 0.103 | 0.125 | +0.038 (p 0.109) | +0.060 (p 0.109) |
| turns | 8 | 3.67 | 7.33 | 8.83 | +3.667 (p 0.109) | +4.500 (p 0.109) |
| seconds | 8 | 70.7 | 83.7 | 91.4 | +11.983 (p 0.109) | +21.850 (p 0.109) |
