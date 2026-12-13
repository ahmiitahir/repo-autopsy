# Blind task set

The held-out run is the project's strongest result and its weakest on provenance: the same person wrote
the 22 rules and then the eight tasks they were tested on. This study takes the tasks from people who have
never seen the skill, and measures the one thing provenance cannot fix.

Design and every fixed decision: `PREREGISTRATION_blind_tasks.md`. Read it before running anything.

    python3 fetch_issues.py --selftest        # 17 filter cases, no network; must pass first
    python3 fetch_issues.py                   # harvest, filter, seeded stratified sample of 16
    python3 fetch_issues.py --pages 5         # widen if the one-per-repo rule leaves too few

Outputs: `candidates.csv` (everything that passed), `tasks_selected.csv` (the 16), `fetch_funnel.json`
(every drop, counted by reason).

## The two problems, and which is actually solvable

Taking tasks from closed GitHub feature requests filed before 2026 fixes **task** provenance: nobody who
wrote them had seen the skill, and the exclusion filter throws out any issue whose own text raises
security, so the task never asks for the thing being measured.

It does **not** fix **check** provenance. The hidden checks still have to be written by someone who knows
what to check, and that is the skill's author. So the checks are not defended, they are labelled: each
safety check is marked rule-covered or rule-uncovered before any run, and the skill's effect is reported
separately on each. The co-primary outcome is the rule-uncovered one. If it comes out near zero, the
finding is that the skill does what its 22 rules say and no more, and that is what gets written.

## Next, in order

1. `--selftest`, then harvest, then check `fetch_funnel.json` for a sane funnel.
2. Rewrite each selected issue into a task, logging the transcript into `task_provenance/`. The rewriting
   process must not be shown `skill/SKILL.md` or `skill/rules.csv`.
3. Write and label the hidden checks; freeze and publish the labelling before the first run.
4. 16 tasks x 3 arms x 3 runs = 144 runs on the existing v2 harness. The held-out run cost $7.24 for 72.
