# Repo Autopsy: what we did and what we found

This page tells the story of the project in plain language, with the counts, so that a tester or a reader can see how much work is behind it and how much weight the results can bear. The short version of the numbers is in the main `README.md`. The full evidence is in `validation/`.

## 1. Where it started: three papers

The project began as a research study of code written with and without large language models: "GitHub Repo Autopsy", and two linked papers, written with co-authors (Abdullah Ilyas and Abdul Moeez Siddiqui). The main data:

- a matched comparison of 144 pairs of repositories, 288 in total: one repository with signs of LLM involvement and one human-written, matched by language and size, in Python and in JavaScript or TypeScript;
- an experiment on how Claude describes the architecture of a codebase, with 166 assessments of 26 repositories: 90 across five levels of prompt detail, 36 repeat runs at the lowest and highest level, and 40 on repositories carrying an LLM signal.

From these came a list of rules and checks, each with a strength label: Holm-significant after size adjustment, an uncorrected lead, or plain standard practice. The observational design means the rules are signals, not proof that they prevent bugs.

## 2. Turning the research into a product (December 2026)

Two things were built from the rules:

- **A skill for Claude Code** (`skill/`): a `SKILL.md` that tells Claude how to plan, write, test and check code, plus reference files on structure, testing, security, secrets, dependencies and how to describe an architecture honestly. It went through five versions, 0.1 to 0.5.
- **A read-only MCP server** (`mcp-server/`, package `repo-autopsy-mcp`): seven tools that Claude, or any MCP client, can call: complexity, import cycles, security patterns, secrets, dependencies, a check of architecture claims, and a one-call `quality_report`. It went through eleven versions, 0.1.0 to 0.2.5, and has 279 automated tests. It started life under the name RepoGuard and was renamed in 0.2.0.

The server itself was checked by an AI testing assistant (the CARBON plugin) in three rounds. Those rounds found real bugs, for example a lock file of the wrong shape that crashed a tool, a named pipe in a project that hung every tool, and a failed gitleaks run that returned an empty list that looked like a clean history. They were fixed in 0.1.3 and 0.2.1. The third round, on the quieter 0.2.4 scanner, found the worst bug of the project: a line whose code contained the text of a suppression comment as data silenced its own finding, so a real problem vanished with no sign to the user. It was fixed in 0.2.5 along with two smaller faults. The same assistant tested the experiment's graders and found that one task's check contradicted its own prompt, which led to Amendment 3 below.

## 3. The question: does it make Claude write safer code?

An experiment, because a good-sounding rule list proves nothing. Three conditions, same tasks, same model (Claude Sonnet 5.5 in Claude Code):

- **A**: Claude with nothing added;
- **B**: Claude with the skill;
- **C**: Claude with the skill and the server.

Each task has a prompt that says nothing about security, and hidden checks that the graders run on the finished app. Each task has a secure and an insecure reference app, and a self-test that requires the secure one to pass everything and the insecure one to fail every safety check. The plan was written down in `validation/PREREGISTRATION_v2.md` before each run, with five dated amendments (1, 2, 3, 4 and 4b) that were also written before the data they affect.

| Step | What | Claude runs | Result |
|---|---|---|---|
| Calibration | 29 tasks, condition A only, 2 runs each | 58 | On 23 of 29 tasks Claude already scored above 0.85 on the safety checks. Little room to improve. |
| Pilot | 3 tasks across A, B, C | 9 | Everything finished; the setup works. |
| Main run | 5 tasks plus one exploratory, A, B, C, 3 runs each | 54 ($3.27) | No detectable difference on the primary test. One task (SSRF) moved, and it was seen after the fact. |
| Grader pilot | 8 new tasks, A only | 8 | Found a fault in my grader (apps that connect to a checked IP address themselves could not pass the functional checks). Fixed before the main run, Amendment 4b. |
| Held-out run | 8 new tasks that fetch a caller-supplied URL, A, B, C, 3 runs each | 72 ($7.24) | Without the skill, 7 of 24 runs failed at least one address check. With the skill, 0 of 48. |

That is at least 201 Claude Code runs, over about $10 of API-equivalent cost for the two main runs alone (the calibration and pilot runs were not summed).

## 4. What we found, and what we did not

**What the data supports.** On the features that fetch a URL the user supplies, Claude without the skill sometimes writes an app that will fetch an address on its own machine (loopback, a private address, a metadata address, or a redirect to one). With the skill, none of the 48 runs did. Claude without any help already writes safe code on most other things we tested.

**What it does not support.**

- The preregistered test of the held-out run was not significant: four of the eight tasks were already at the maximum without the skill, so only four could differ, and the smallest possible p-value was 0.125. The preregistration wrongly said the test could reach significance. A secondary test that I had also preregistered, comparing runs within each task, did reach significance, but it describes these eight tasks only.
- The server added nothing measurable on top of the skill: B and C scored the same on every task.
- We do not know which part of the skill did the work. The security file was opened in fewer than half of the runs, yet every run with the skill passed.
- The skill's security text describes the same checks the graders test, so this shows Claude follows a checklist it was given. It does not show that the skill finds problems nobody told it about.
- One vulnerability class, tasks written by the same people who wrote the skill, one model, Python only.

**Mistakes made on the way, and fixed in the open.** A task whose check contradicted its prompt (r5). A promising result on one task that was only noticed after the fact (s1), and was therefore not used as evidence. A grader that could not see apps that connect straight to a checked address. A comparison that was first reported as unchanged when it had in fact changed for the three apps that use urllib. Each is written down in the preregistration or the results file.

## 5. Why testers matter

Everything above measures what Claude writes in a controlled setting. Version 0.2.4 added one more measurement: on 901,314 lines of code outside the study, the scanner now reports 31 findings instead of 70, and every one that remains is a correct hit on the rule as written. What none of it tells us is whether the tool installs on your machine, whether its findings on your own project are worth acting on, or whether anyone would use it twice. That is what your test answers, and it is the part I cannot measure myself.

## 6. Map of the repository

| Where | What |
|---|---|
| `README.md` | The summary, install, privacy, measured results, limits |
| `skill/` | The skill (`SKILL.md`, reference files, `rules.csv`) |
| `mcp-server/` | The MCP server, its tests, `scripts/try_it.py` to run it without an AI tool |
| `evidence/` | Study tables behind the rules |
| `validation/PREREGISTRATION_v2.md` | The plan and all amendments |
| `validation/RESULTS_v05_heldout.md` | The held-out results, unedited analysis output and my reading |
| `validation/v2/` | Graders, tasks, reference apps, scoring and analysis scripts, result tables |
| `docs/TESTER_GUIDE.md` | How to try it |
| `docs/FEEDBACK_FORM.md` | What to send back |
