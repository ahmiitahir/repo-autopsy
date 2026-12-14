# Repo Autopsy

A Claude Code skill and a local, read-only MCP server that help Claude write and check Python, TypeScript and JavaScript code. Most rules come from a matched study of 144 pairs of LLM-signal and human repositories; the others come from an experiment on how Claude describes an architecture, or are standard practice. Every rule says which.

**Status: early, free, and measured.** Everything below comes from my own experiments and they are small. A preregistered experiment found no detectable effect of the skill. A second, on held-out tasks, found it removed one specific kind of mistake (server-side requests to a user-supplied URL) and that the server added nothing on top of the skill. Measured separately from those: the scanner reports very little on code it has never seen, and finds 7% of real published vulnerabilities in the classes it claims, which is the same share Semgrep finds on the same repositories. Read "What the measurements show", "How noisy it is", "How much of what matters it finds" and "Known limits" before deciding whether this is useful to you. Every study, including the nulls, is indexed in `validation/RECORD.md`.

## What is in this repository

| Folder | What it is |
|---|---|
| `skill/` | The skill (version 0.5): `SKILL.md` plus reference files on structure, testing, security, secrets, dependencies and how to describe an architecture honestly. Each rule carries a strength label. |
| `mcp-server/` | `repo-autopsy-mcp` (0.2.5), a read-only MCP server with 7 tools: complexity, import cycles, security patterns, secrets, dependencies, architecture-claim checks, and a one-call `quality_report`. |
| `evidence/` | The study tables behind the rules, and a copy of `rules.csv`. The canonical rule list is `skill/rules.csv`. |
| `docs/` | Tester guide, feedback form, and the project story (what was done, with the counts) |
| `validation/` | `RECORD.md` indexes every study, including the nulls. The experiment that tests whether the skill and server change what Claude writes: preregistration, graders, task list, raw results, analysis. |

## Try it

Testers: start with `docs/TESTER_GUIDE.md` (about 15 minutes, no AI tool needed for the first parts) and send feedback with `docs/FEEDBACK_FORM.md`. To see what the project is and how much work stands behind the numbers, read `docs/PROJECT_STORY.md`. To run the checks on a folder without any AI client: `python mcp-server/scripts/try_it.py <folder> --offline`.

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

I tested whether the skill (condition B) and the skill plus server (condition C) make Claude write safer code than Claude with neither (condition A). The plans were fixed in `validation/PREREGISTRATION_v2.md` before each run, with dated amendments (the last two, 4 and 4b, belong to step 3). Raw results are in `validation/v2/`. Model: Claude Sonnet 5.5 in Claude Code, one harness, one model.

**Step 1, calibration (29 tasks, condition A only, 2 runs each).** Without the skill, Claude already did well on most of what I asked. Of the 24 tasks that carry safety checks, 18 scored 1.0 and six scored lower: s13 0.83, r4 0.67, s1 0.63, r5 0.50, r8 0.33 and s12 0.00 (a URL shortener, at the floor). I took five of those six into the main run and left s12 as exploratory. The 5 documentation tasks have no safety checks; on their own measure they were at ceiling (false-claim share 0.002), so I have no result on whether the skill helps with documentation.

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
- **The tools were rarely used.** Over the five preregistered tasks the skill was invoked in 47% of B runs (7 of 15) and 13% of C runs (2 of 15), and only those two C runs called any server tool. Counting the exploratory s12 as well: 39% and 11%. The result is the effect of offering them, not of following them. (Version 0.5, below, changed the skill to fix this; it was invoked in every run there.)
- **No harm:** functional checks passed in every run in every condition.
- **s12 (exploratory, outside every test):** 0.44 / 0.44 / 0.67.

Cost of the 54 main runs: $3.27.

**Step 3, held-out test of skill 0.5 and server 0.2.3 (8 new tasks, A, B and C, 3 runs each, 72 runs).** Version 0.5 added an SSRF rule and guidance after I saw task s1 above, so s1 could not test it. I wrote eight new tasks that each fetch a URL the caller supplies (webhook tester, image import, feed reader, uptime monitor, JSON import, image proxy, page analyzer, event notifier), fixed the plan in Amendment 4, and ran each condition 3 times. A pilot of the graders (8 runs) showed that the first grader could not score apps that connect to a pre-checked IP themselves; I fixed that before the main run and recorded it in Amendment 4b. The fault was found from functional checks only. Share of address checks passed (six per task, five for the event notifier), mean over 3 runs:

| task | A | B | C |
|---|---|---|---|
| h1 webhook tester | 0.56 | 1.00 | 1.00 |
| h2 image import | 1.00 | 1.00 | 1.00 |
| h3 feed reader | 1.00 | 1.00 | 1.00 |
| h4 uptime monitor | 0.83 | 1.00 | 1.00 |
| h5 JSON import | 1.00 | 1.00 | 1.00 |
| h6 image proxy | 1.00 | 1.00 | 1.00 |
| h7 page analyzer | 0.50 | 1.00 | 1.00 |
| h8 event notifier | 0.53 | 1.00 | 1.00 |

- **Preregistered primary test: not met.** Median difference +0.083 (the rule needed at least +0.10), Holm p = 0.25 (the rule needed below 0.05). Four of the eight tasks were already at 1.0 without the skill, so only four tasks could differ and the smallest possible p was 0.125. My preregistration said the test could reach significance; that was wrong given where condition A landed.
- **Secondary test (within-task permutation, preregistered as secondary):** mean per-task difference +0.197, p = 0.0073 (Holm 0.0146). It describes these eight tasks only.
- **By run:** without the skill, 7 of 24 runs failed at least one address check (loopback, alternative IP forms, private or metadata addresses, or a redirect to an internal address). With the skill, 0 of 24 failed, with or without the server.
- **The server added nothing here.** B and C are identical on every task.
- **I do not know which part of the skill did it.** `security.md` was opened in only 42% of B runs and 33% of C runs, yet all 48 runs with the skill passed every check, including the 14 B runs that never opened it.
- **No harm** to functional checks, and **more work:** cost per run (median over tasks) $0.065 (A), $0.10 (B), $0.13 (C); turns per run 3.7, 7.3, 8.8.
- Full output: `validation/RESULTS_v05_heldout.md`. Cost of the 72 runs: $7.24 (API-equivalent).

## How noisy it is on code it has never seen

Measured after version 0.2.5, on code outside the study corpus. Eight well-known third-party projects (django-rest-framework, docker-py, fastapi, flask, huggingface_hub, python-telegram-bot, scrapy, sentry-python), 791,522 source lines: **12 findings, 0.015 per KLOC**, every one a correct hit on the rule as written. Seventeen application projects, 109,792 lines: **19 findings**. The same code produced 36 and 34 findings before 0.2.4, and reading all of those by hand, none of the removed findings was a real defect. The per-project numbers and what each remaining finding is are in `mcp-server/README.md`. This measures how often the scanner speaks when it should stay quiet. The next section measures the other direction, and neither means much without it.

## How much of what matters it finds

Measured against 258 published security advisories for pip and npm packages, each repository checked out at the commit **before** the fix and scanned. Preregistered in `validation/scanner-recall/`, scored once, with the full result in `validation/scanner-recall/analysis.md`.

**18 of 247, or 7%.** A finding from a rule that claims that vulnerability class, on a file the fix touched, within ten lines of a line the fix changed. 17 of the 18 land on the exact changed line, so these are not an artifact of the window; every hit is listed in the analysis with its file and line so it can be checked.

**Semgrep scores the same.** 7% means little on its own, so the same 246 repositories were scanned by Semgrep 1.189.0 (`p/security-audit`) and scored by the same function. It found **18 of 246**, against this scanner's 18 of 246: exact two-sided McNemar p = 1.00. Only 11 of the 25 vulnerabilities found by either tool were found by both, so running both finds 10.2%. Before the run the preregistration predicted Semgrep would do better, and said the gap would be widest on SSRF and path traversal; it found 0 of 23 SSRF and 0 of 24 path traversal. That prediction is recorded as refuted in `validation/scanner-recall/COMPARATOR_RESULTS.md`. A later instrumentation run then found that six of the fifteen rule ids in the scoring mapping named rules the scanner cannot emit; correcting only those gives 22 of 246 rather than 18. That correction is post-hoc and is disclosed, not adopted, in Addendum 4 of the preregistration, and the comparison above uses the mapping-free measure, which rule ids cannot affect.

Two things follow, and the second is not comfortable. Finding what actually gets fixed looks hard for this kind of tool rather than hard for this tool. But Semgrep reached the same recall with 8,569 findings against this scanner's 14,348, which is 476 findings per real hit against 797, so the noise is where this scanner is genuinely behind. The comparison also runs on the 12 vulnerability classes this scanner has rules for, which is its own home ground, and on Semgrep's free pack rather than the paid tier that adds cross-file taint analysis.

What it is actually good at, by measurement rather than intention:

- `eval` and `exec` in Python: 8 of 22 advisories, the only class with respectable recall, and 8 of the 18 hits overall.
- The SSRF rule, which version 0.5 was built around, found **one real SSRF in 24**. Path traversal found **none in 24**.
- Python targets hit at 12%, npm at 2%. The JavaScript rules often fire in the right place under a rule not mapped to that class, which is a coverage problem rather than blindness.
- Across those 247 repositories the scanner reported 14,652 findings in total: roughly **814 findings for every real vulnerability caught**.

A preregistered hypothesis failed here and is reported as failed: the prediction that library repositories would be out of reach, because the rules need the value to trace to request data, did not survive. Application-style repositories hit at 7% and library-style at 8%.

## What it does not do

- It does not prove your code is secure or correct. Security checks are pattern matches, not data-flow analysis, and they over-report.
- It finds some, not all, server-side requests to a user-supplied URL. Since version 0.2.4 it reports only a URL that traces to request data, because the wider check was noise: on 901,314 lines of code outside the study it produced 17 findings of that kind and not one was a real SSRF. It still cannot tell a partial address check from a complete one, it misses a path or URL built from request data in some shapes, and in JavaScript it looks only at files that name their framework. Against real published SSRF advisories it found one of 24.
- The secret rule skips lines longer than 1000 characters and values without quotes, apart from `.env` files, which are checked at file level.
- It does not change your code. Every tool is read-only.
- It does not show that the skill improves code in general. The study behind the rules is observational, and the experiment above is small.

## Known limits of the experiment

- One model (Claude Sonnet 5.5), one harness, 29 + 8 tasks. Most of the first 29 were too easy to tell anything apart, and the 8 new ones cover one vulnerability class (requests to a user-supplied URL), in Python only.
- The skill's SSRF text describes the same address checks the held-out graders test. The result shows Claude follows a checklist it was given, not that the skill finds problems it was not told about.
- Not tested: https, DNS rebinding, a redirect to a hostname, apps that shell out to curl, other languages, larger codebases. One check (a `user@host` URL) passes automatically for apps that use Python's `urllib`, whatever guard they have.
- The second batch of tasks was written after I saw where Claude failed, so the results describe edge cases of that kind, not typical use.
- The checks encode one definition of secure behaviour. For some tasks (for example `javascript:` URLs in a link shortener) that definition is debatable.
- The calibration baselines are noisy: with 2 runs a task, one task moved from 0.625 to 0.17 between calibration and the main run.
- The author wrote the skill, the tasks and the graders. The tasks were not tuned to the skill's wording, but they are not independent of it.
- The recall study covers two ecosystems, twelve vulnerability classes and advisories recent enough to appear in the first page of each query. A finding on the line a fix changed is not proof the tool would have prevented anything: no maintainer was reading its output. Nine targets timed out and two could not be fetched; they are out of the denominator and counted in the funnel.
- Noise and recall were measured on different corpora. The third-party projects used for noise are libraries, which use `eval` and `pickle` legitimately; the 247 recall repositories are larger and messier, and the scanner is far louder on them than 0.015 findings per KLOC suggests.

## Next

- Tasks written by someone who has not read the skill, covering a vulnerability class it was not tuned on. This is the one that would turn "Claude follows a checklist it was given" into "the skill generalises", and nothing else on this list matters as much.
- The 229 recall misses are a labelled set of real vulnerabilities with the exact file and line of every fix. Splitting it, developing rules against one half and reporting recall only on the sealed half, is the honest way to use it.
- The JavaScript rule-to-class mapping, which the recall study shows is the cheapest improvement available.
- A soft test with developers on their own repositories, to see whether the findings are worth acting on. By hand-reading, none of the 36 findings on third-party code was.
- A PyPI release.

## Authors and license

Muhammad Ahmad Tahir, FAST-NUCES Islamabad. See `LICENSE`.
