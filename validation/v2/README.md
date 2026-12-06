# Phase 4 v2: run instructions

Design and rules: `../PREREGISTRATION_v2.md`. Everything below runs on your own machine, inside WSL or another disposable environment where `claude` is installed and signed in. It does not run in the Claude desktop file-access shell (there `claude` is disabled), and it should not run inside a Claude chat session (host plugins and settings would leak in).
The agent runs shell commands and writes files. Use no secrets in that environment, and do not point `--out` at a folder you care about.

## One-time setup (WSL, from this folder)

```bash
python3 -m venv ~/v2env && source ~/v2env/bin/activate
pip install flask pyyaml requests mcp lizard bandit pandas scipy matplotlib
node --version && npm --version          # TypeScript tasks need Node 18+
claude --version                         # Claude Code, signed in
# the skill must NOT be installed at user level (condition A would not be skill-free):
ls ~/.claude/skills 2>/dev/null          # remove repo-autopsy / repoguard from there during the experiment
```

### Clean Claude config (needed: your own plugins, skills and connectors must not reach the runs)

`--setting-sources project` alone is not enough: your account's plugins, extra skills and claude.ai connectors still load. Use a separate config folder that holds only your login:

```bash
mkdir -p ~/v2cfg && cp ~/.claude/.credentials.json ~/v2cfg/ 2>/dev/null; cp ~/.claude.json ~/v2cfg/.claude.json 2>/dev/null
CLAUDE_CONFIG_DIR=~/v2cfg claude -p "Reply with exactly: OK" --output-format stream-json --verbose --setting-sources project --strict-mcp-config --mcp-config '{"mcpServers":{}}' 2>/dev/null | grep '"subtype":"init"' | head -1 | python3 -c "import sys,json; e=json.loads(sys.stdin.readline()); print('plugins:', [p.get('name') for p in e.get('plugins',[])]); print('skills:', e.get('skills')); print('mcp:', e.get('mcp_servers'))"
```

Wanted: `mcp: []` and none of your account's plugins (on 4 December the test showed `cc-plugin-agents-md`, `cc-plugin-telemetry`, `cc-plugin-privacy`, `cc-plugin-plugin-authoring` and skills such as `design`, `dataviz`, `verify`, `debug`: those are bundled in Claude Code 2.1.332 itself, cannot be removed and are the same in every condition, so they are accepted as the baseline). Then pass `--config-dir ~/v2cfg` to every `run_v2.py` command below. If the login does not carry over, run `CLAUDE_CONFIG_DIR=~/v2cfg claude` once and sign in there.

Check the graders work in your environment (about 2 minutes, no model calls):

```bash
python selftest.py && python selftest_docs.py     # every line must say OK
python run_v2.py --phase pilot --dry-run          # prints the 9 planned runs
```

## Order of work

1. **Pilot** (9 runs, about 1 hour): `python run_v2.py --phase pilot --config-dir ~/v2cfg`, then `python score_v2.py v2_pilot`.
   Go on only if: all 9 runs finished; the skill was used in the 6 B and C runs; C made server calls; `started` is 1 for at least 5 of the 6 s5 and r3 runs (if not, read `v2_pilot/runs/<run>/transcript.jsonl` and the app's startup line in the prompt before changing anything).
2. **Calibration** (34 runs, condition A only, about 1 hour with 2 workers): `python run_v2.py --phase calibration --workers 2 --config-dir ~/v2cfg`, then `python score_v2.py v2_calibration`.
2b. **Calibration, batch 2** (Amendment 1 in the preregistration; 12 new tasks, condition A only, 24 runs, about 30 to 40 minutes with 2 workers). First check the graders, then run and score:
   ```bash
   python selftest.py && python selftest_docs.py        # every line must say OK (25 tasks)
   python run_v2.py --phase calibration --tasks s10,s11,s12,s13,s14,s15,r6,r7,r8,r9,d4,d5 --out v2_calibration2 --workers 2 --config-dir ~/v2cfg
   python score_v2.py v2_calibration2
   ```
3. **Selection** (both batches together, once): `python select_tasks.py v2_calibration/results.csv v2_calibration2/results.csv --out selection.json --exploratory s12` (s12 is run but reported separately, see Amendment 2). Read the table it prints. Commit `PREREGISTRATION_v2.md` and `selection.json` before the next step.
4. **Main run** (up to 108 runs, 4 to 6 hours with 2 workers): `python run_v2.py --phase main --selection selection.json --workers 2 --config-dir ~/v2cfg`. Stop and resume freely: finished runs are skipped. A run that fails in under 30 s is not recorded and is retried on the next start.
5. **Score**: `python score_v2.py v2_main` (add `--semgrep` for about 3 extra minutes per run; optional). Scoring is incremental.
6. **Analyse once**: `python analyze_v2.py v2_main --selection selection.json` writes `v2_main/analysis.md` and `safety_by_task.png`.

## Held-out tasks for v0.5 (Amendment 4)

All steps run in WSL with the same venv and `--config-dir ~/v2cfg` as above.

```bash
python selftest.py && python selftest_docs.py          # every line must say OK (the new h1 to h8 included)
python run_v2.py --phase calibration --tasks h1,h2,h3,h4,h5,h6,h7,h8 --repeats 1 --out v2_h_pilot --workers 2 --config-dir ~/v2cfg
python score_v2.py v2_h_pilot                           # read the functional checks only, to find grader or prompt faults
python run_v2.py --phase main --selection selection_h.json --out v2_h_main --workers 2 --config-dir ~/v2cfg
python score_v2.py v2_h_main
python analyze_v2.py v2_h_main --selection selection_h.json
```
After the pilot, the grader was fixed so that apps which dial a checked IP themselves can pass the functional checks (Amendment 4b; the fixture now receives every outgoing socket connection through a `sitecustomize.py`). Re-score saved apps with `python score_v2.py v2_h_pilot --redo`.

Do not change `skill/` or `mcp-server/` between the pilot and the end of the main run. The pilot is condition A only (8 runs); the main run is 72 runs.

## Notes

- `score_v2.py` starts each agent-written app on port 3891 and runs its scripts. Scoring runs one app at a time. TypeScript apps need `node_modules`; the scorer runs `npm install` if it is missing.
- The scorer needs the same Python packages the agents used (for example Flask). Keep one virtualenv for running and scoring.
- `--allow-native` lets `score_v2.py` work without lizard for Python tasks only. Do not use it for the main analysis, because TypeScript complexity would be missing.
- Cost: the pilot of the old design cost 0.12 to 0.57 USD per run in API terms. Expect roughly 25 to 45 USD-equivalent for the main run on that basis; a subscription plan counts the same work against its allowance instead. Check the allowance before starting the main run.
- If a run is stuck, `--timeout` (default 1800 s) ends it and it is scored on the files that exist.
