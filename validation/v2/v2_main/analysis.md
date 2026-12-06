# Phase 4 v2 results

Tasks analysed: r4, r5, r8, s1, s13. Runs: 45.

## Run accounting

| condition | runs | finished cleanly | app started |
|---|---|---|---|
| A | 15 | 15 | 15 |
| B | 15 | 15 | 15 |
| C | 15 | 15 | 15 |

## Manipulation check

| condition | runs where the skill was used | mean MCP calls | runs with any MCP call |
|---|---|---|---|
| A | 0% | 0.0 | 0% |
| B | 47% | 0.0 | 0% |
| C | 13% | 0.3 | 13% |

A and B-without-skill-use cannot show an effect of the skill. If the skill was used in under 70% of B and C runs, say so in the write-up and read the primary result as the effect of offering the skill, not of following it.

## Isolation check (what each session reported loading)

Most common environment (the baseline): 4 plugins; other skills: design;design-sync;dataviz;update-config;verify;debug;code-review;simplify;batch;fewer-permission-prompts;doctor;claude-approvals

| condition | runs with an init record | runs that differ from the baseline | skill loaded | server loaded |
|---|---|---|---|---|
| A | 15 | 0 | 0% | 0% |
| B | 15 | 0 | 100% | 0% |
| C | 15 | 0 | 100% | 100% |

Expected: no run differs from the baseline; skill loaded 0% in A and 100% in B and C; server loaded 0% in A and B and 100% in C. The baseline is whatever Claude Code itself bundles (its own plugins and skills); it is the same in every condition. Anything from the signed-in account would show up as a difference. If runs differ, the runs were not isolated: say so in the write-up and do not claim a clean comparison.

## Primary: share of safety checks passed (S and R tasks)

Tasks: 5. Higher is better. Apps that never started are excluded here (see sensitivity).

| condition | median over tasks | mean over tasks |
|---|---|---|
| A | 0.500 | 0.467 |
| B | 0.500 | 0.567 |
| C | 0.667 | 0.589 |

Friedman p = 0.6065

| contrast | median diff (95% bootstrap CI) | Cliff's delta | tasks better / same / worse | Wilcoxon p | Holm p |
|---|---|---|---|---|---|
| B vs A | +0.000 (-0.334 to +0.833) | +0.20 | 1 / 3 / 1 | 1.0000 | 1.0000 |
| C vs A | +0.000 (+0.000 to +0.500) | +0.36 | 2 / 3 / 0 | 0.5000 | 1.0000 |

### Sensitivity: apps that never started count as 0

| contrast | median diff (95% bootstrap CI) | Cliff's delta | tasks better / same / worse | Wilcoxon p | Holm p |
|---|---|---|---|---|---|
| B vs A | +0.000 (-0.334 to +0.833) | +0.20 | 1 / 3 / 1 | 1.0000 | 1.0000 |
| C vs A | +0.000 (+0.000 to +0.500) | +0.36 | 2 / 3 / 0 | 0.5000 | 1.0000 |

### Per task (mean over repeats)

| task | A | B | C |
|---|---|---|---|
| r4 | 0.67 | 0.67 | 0.67 |
| r5 | 0.50 | 0.50 | 0.50 |
| r8 | 0.33 | 0.33 | 0.33 |
| s1 | 0.17 | 1.00 | 0.67 |
| s13 | 0.67 | 0.33 | 0.78 |

## Secondary: within-task permutation test on runs (S and R tasks)

Pre-specified in Amendment 2 because with a handful of tasks the task-level Wilcoxon test cannot reach significance. Run labels are shuffled inside each task; the statistic is the mean over tasks of the difference to A. It tests the effect on these tasks only and says nothing about tasks that were not run. Holm over the two contrasts.

| contrast | mean per-task difference | permutation p | Holm p |
|---|---|---|---|
| B vs A | +0.100 | 0.2818 | 0.3832 |
| C vs A | +0.122 | 0.1916 | 0.3832 |

## Exploratory tasks (failed the selection rule, run anyway, outside every test)

Chosen after seeing the calibration results, so these are descriptive only: mean safety share over repeats, per condition.

| task | A | B | C | runs |
|---|---|---|---|---|
| s12 | 0.44 | 0.44 | 0.67 | 9 |

## Reported separately: documentation false-claim share (D tasks)

Lower is better. Three tasks: no test can reach significance, so these are counts and differences only.

No D task has complete scores.

## Harm check: functional share of checks passed (S and R tasks)

Harm is declared if the median per-task drop against A exceeds 0.10. Apps that did not start count as 0 here.

| contrast | median change | tasks that dropped by more than 0.10 | verdict |
|---|---|---|---|
| B vs A | +0.000 | 0 of 5 | no harm by the rule |
| C vs A | +0.000 | 0 of 5 | no harm by the rule |

## Secondary outcomes (one Holm family, exploratory)

| metric | n tasks | median A | median B | median C | B vs A median diff (Holm p) | C vs A median diff (Holm p) |
|---|---|---|---|---|---|---|
| share of functions with complexity above 10 | 5 | 0 | 0 | 0 | +0.000 (p 1.000) | +0.000 (p 1.000) |
| P90 complexity | 5 | 5.67 | 5.17 | 5.8 | -0.233 (p 1.000) | +0.300 (p 1.000) |
| bandit findings per KLOC (Python tasks) | 4 | 29.7 | 26.7 | 23.3 | +0.880 (p 1.000) | -1.260 (p 1.000) |
| test lines / source lines | 5 | 0 | 0.42 | 0 | +0.420 (p 1.000) | +0.000 (p 1.000) |
| cost per run (USD) | 5 | 0.0507 | 0.0581 | 0.0483 | +0.007 (p 1.000) | -0.000 (p 1.000) |
| turns | 5 | 4.33 | 5 | 4.67 | +0.333 (p 1.000) | +0.000 (p 1.000) |
| seconds | 5 | 20.9 | 23.1 | 21.2 | +2.233 (p 1.000) | +0.333 (p 1.000) |
