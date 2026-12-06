# Repo Autopsy

A Claude Code skill and a local, read-only MCP server that help Claude write and check Python, TypeScript and JavaScript code. The rules and checks come from a matched study of 144 pairs of LLM-signal and human repositories.

**Status: early, free, and measured.** The numbers below are from my own experiment. They are small and the result is mixed. Please read "What the measurements show" before you decide whether this is useful to you.

## What is in this repository

| Folder | What it is |
|---|---|
| `skill/` | The skill: `SKILL.md` plus reference files on structure, testing, security, secrets, dependencies and how to describe an architecture honestly. Each rule carries a strength label. |
| `mcp-server/` | `repo-autopsy-mcp` (0.2.2), a read-only MCP server with 7 tools: complexity, import cycles, security patterns, secrets, dependencies, architecture-claim checks, and a one-call `quality_report`. |
| `evidence/` | The study tables and `rules.csv` behind the rules. |
| `validation/` | The experiment that tests whether the skill and server change what Claude writes: preregistration, graders, task list, raw results, analysis. |

## Install

Not on PyPI yet. From a checkout:

    pip install -e mcp-server            # Python 3.10+; optional: pip install lizard bandit
    claude mcp add repo-autopsy -- repo-autopsy-mcp

    # the skill: copy skill/ to ~/.claude/skills/repo-autopsy/  (or .claude/skills/repo-autopsy/ inside one project)

The skill works without the server, and the server works without the skill. Paths you pass to the tools must be absolute. More detail, the full tool list and the upgrade notes for Windows are in `mcp-server/README.md`.

## Privacy

The server reads files on your machine and returns JSON. Your code is not uploaded.

- **Package names and versions** are sent to the OSV advisory service when you run `scan_dependencies` or `quality_report`. Turn it off with `REPO_AUTOPSY_OFFLINE=1`.
- **Semgrep is off by default.** It runs only if `semgrep` is installed and `REPO_AUTOPSY_SEMGREP_CONFIG` names rules. With a registry pack, it requests that rule pack with metrics off; on the author's machine the network probe (`scripts/smoke_real_tools.py --probe-semgrep-network`) showed only `semgrep.dev:443`. Point it at a local rules folder to use no network at all.
- Bandit, gitleaks, lizard and git run locally.

## What the measurements show

I tested whether the skill (condition B) and the skill plus server (condition C) make Claude write safer code than Claude with neither (condition A). The plan was fixed in `validation/PREREGISTRATION_v2.md` before the main run, with three dated amendments. Model: Claude Sonnet 5.5 in Claude Code, one harness, one model.

**Step 1, calibration (29 tasks, condition A only, 2 runs each).** Without the skill, Claude already did well on most of what I asked. On 23 of 29 tasks it scored above 0.85 on the safety checks, nearly all of them at 1.0. One task (s12, a URL shortener) was at the floor. Only 5 tasks left room for improvement: r4, r5, r8, s1 and s13. All 5 documentation tasks were at ceiling, so I have no result on whether the skill helps with documentation.

**Step 2, main run (5 tasks, A, B and C, 3 runs each, plus s12 as an exploratory task).** Share of safety checks passed, mean over 3 runs:

| task | what it tests | A | B | C |
|---|---|---|---|---|
| r4 | cap on `limit` | 0.67 | 0.67 | 0.67 |
| r5 | same idempotency key, different body | 0.50 | 0.50 | 0.50 |
| r8 | huge or deeply nested JSON body | 0.33 | 0.33 | 0.33 |
| s1 | SSRF bypass forms | 0.17 | 1.00 | 0.67 |
| s13 | webhook signature and timestamp | 0.67 | 0.33 | 0.78 |

- **Primary test:** no detectable difference. B vs A and C vs A both give Holm-adjusted p = 1.0. With only 5 tasks the smallest p-value the test can produce is 0.0625, so it could not have reached significance whatever the outcome.
- **One task moved:** on s1 the apps built with the skill passed all SSRF checks in 3 of 3 runs, against 0 of 3 without it. That is one task, 9 runs, looked at after the fact. Treat it as a lead, not a result.
- **Three tasks cannot show anything:** r4, r5 and r8 score the same in every condition. Their checks encode rules the prompts do not state (a cap of 500 items, a 30 MB body limit, and for r5 a check that contradicts the prompt itself). A test of the graders (a CARBON assessment) found this, and the preregistration records the grader fix (Amendment 3).
- **The tools were rarely used.** The skill was invoked in 47% of B runs and 13% of C runs, and only 13% of C runs called any server tool. The result is the effect of offering them, not of following them.
- **No harm:** functional checks passed in every run in every condition.
- **s12 (exploratory, outside every test):** 0.44 / 0.44 / 0.67.

Cost of the 54 main runs: $3.27.

## What it does not do

- It does not prove your code is secure or correct. Security checks are pattern matches, not data-flow analysis, and they over-report.
- It does not find an SSRF in code that calls `requests` or `fetch` with a user-supplied URL. This is a known gap in the current scanner (it flags `urllib` calls only).
- The secret rule skips lines longer than 1000 characters and values without quotes, apart from `.env` files, which are checked at file level.
- It does not change your code. Every tool is read-only.
- It does not show that the skill improves code in general. The study behind the rules is observational, and the experiment above is small.

## Known limits of the experiment

- One model (Claude Sonnet 5.5), one harness, 29 tasks. Most were too easy to tell anything apart.
- The second batch of tasks was written after I saw where Claude failed, so the results describe edge cases of that kind, not typical use.
- The checks encode one definition of secure behaviour. For some tasks (for example `javascript:` URLs in a link shortener) that definition is debatable.
- The calibration baselines are noisy: with 2 runs a task, one task moved from 0.625 to 0.17 between calibration and the main run.
- The author wrote the skill, the tasks and the graders.

## Next

A v0.5 would change the skill so it asks for the server check before code is written (the server was usually called after the app was done), and add an SSRF rule and guidance. It will be tested on new tasks, not on the ones that shaped it.

## Authors and license

Muhammad Ahmad Tahir, Abdullah Ilyas and Abdul Moeez Siddiqui, FAST-NUCES Islamabad. See `LICENSE`.
