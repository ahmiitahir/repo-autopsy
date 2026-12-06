# repo-autopsy-mcp (v0.2.3)

A read-only MCP server that checks a local Python, TypeScript or JavaScript project. The checks come from a matched study of 144 LLM-signal and human repository pairs. Your code stays on your machine: the server reads files and returns JSON.

## Network use

Everything the server can send over the network, and how to turn it off:

| Call | When | What leaves your machine | Off switch |
|---|---|---|---|
| OSV advisory lookup | `scan_dependencies`, `quality_report` | Package names and versions | `REPO_AUTOPSY_OFFLINE=1` or `offline=true` |
| Semgrep rule download | `scan_security`, `quality_report`, only if `semgrep` is installed **and** `REPO_AUTOPSY_SEMGREP_CONFIG` is set to a registry pack such as `p/security-audit` | A request for that rule pack. Run with `--metrics=off`. Semgrep documents that source code is not uploaded; `scripts/smoke_real_tools.py --probe-semgrep-network` lists the hosts it contacts on your machine. | Leave `REPO_AUTOPSY_SEMGREP_CONFIG` unset (the default: semgrep is not run), point it at a local rules file or folder, set `REPO_AUTOPSY_OFFLINE=1` (a registry pack is then refused), or pass `use_external_tools=false` |

`REPO_AUTOPSY_OFFLINE` is a switch for the whole server: a tool argument of `offline=false` cannot turn it back on. `1`, `true`, `yes` and `on` enable it; `0`, `false` and an empty value do not. Bandit, gitleaks, lizard and git run locally. Semgrep is off unless you name rules in `REPO_AUTOPSY_SEMGREP_CONFIG`: a local rules file or folder (works offline), or a registry pack (needs the network).

## Tools

| Tool | What it returns |
|---|---|
| `scan_complexity` | Cyclomatic complexity per function: median, P90, share above the limit, worst offenders |
| `scan_cycles` | Import graph, cycles, files in cycles, instability |
| `scan_security` | Pattern findings, each with a rule id and an evidence tier (standard practice, uncorrected lead, Holm-significant) |
| `scan_secrets` | Secret-like strings in the tree (values masked), `.env` files that no `.gitignore` rule covers or that git tracks |
| `scan_dependencies` | Pinned packages and OSV advisory IDs. Reads `requirements*.txt`, `pyproject.toml`, `Pipfile(.lock)`, `poetry.lock`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml` and lists the lock files it sees but cannot read |
| `verify_architecture_claims` | Missing paths, component coverage, dependency precision, recall and F1 against the import graph. Pass `cited_paths`, `components` and `dependencies` as plain arguments, or the same three keys as `claims_json` |
| `quality_report` | All of the above as per-area statuses and a fix-first list. No composite score. |

## Install and connect

    pip install -e .            # needs Python 3.10+; optional: pip install lizard bandit
    claude mcp add repo-autopsy -- repo-autopsy-mcp

**Moving from repoguard-mcp (0.1.x):** run `pip uninstall repoguard-mcp` and `claude mcp remove repoguard`, then install this package and add it as shown above. Rename any `REPOGUARD_*` variable you set.

**Upgrading on Windows:** close Claude Code (or stop the `repo-autopsy-mcp.exe` process) before `pip install`. While Claude Code is running it holds the program file open, and pip fails with `WinError 32` and leaves the old version in place. After the install, start Claude Code again and run `claude mcp list` to see `repo-autopsy` connected.

Paths passed to the tools must be absolute (`/home/me/project`, `C:\Users\me\project`). Surrounding quotes are removed; a relative path, a URL, a file and a folder that does not exist each get their own error message.

Optional: `REPO_AUTOPSY_ROOTS=/path/a:/path/b` limits which folders the tools may read (`;` separates paths on Windows). Without it, any folder the account can read is allowed except an empty path, a home folder and a filesystem root. Set it for any shared or sensitive machine.

## Known limits

- The SSRF rule (X-SSRF) is a pattern check on one file. It does not follow a URL across files, does not run the code, and treats any file that mentions an address check as guarded, so a partial check (for example one that blocks link-local addresses but not loopback) looks the same as a complete one. A finding is a place to look, not proof of a vulnerability, and silence is not proof of safety.
- The generic secret rule skips lines longer than 1000 characters.

- JS/TS complexity needs `lizard`. Without it those files are skipped and the result says so.
- Security checks are pattern matches, not data-flow analysis. Expect false positives (for example, a SQL string assembled from fixed fragments is flagged). `bandit` is used if installed; `semgrep` only if installed and `REPO_AUTOPSY_SEMGREP_CONFIG` is set.
- The generic password/secret/token rule has two parts. The plain rule matches `password = "..."` and `password: '...'` with the name standing alone. Since 0.2.2 a wider rule also matches a name with a prefix or suffix (`DB_PASSWORD`, `githubToken`, `SECRET_KEY`), a quoted key (`"password": "..."`) and an index (`config["api_secret"] = "..."`), but only when the value looks random (a letter and a digit, enough character variety, a UUID, or symbols such as `!` and `#`), and never in `.md`, `.rst`, `.txt` or `.adoc` files, in a field named like a hash or digest, or for a path. Wider findings are medium severity and low confidence. Still not found: a value without quotes (`password: hunter2xyz` in YAML), a human-chosen value without digits (`SECRET_KEY = 'my_blog_secret'`), a value inside a longer expression, and a value that is split across lines. Random-looking values that are not secrets (a pagination cursor in a config file, a hash in a field with another name) can still be reported. The provider-specific rules (AWS, GitHub, Slack, Stripe, Google, private keys) are not affected.
- Git history is scanned for secrets only if `gitleaks` is installed and runs successfully; if it fails, `history_findings` is null and a note says why.
- The `bandit`, `semgrep`, `gitleaks` and `lizard` wrappers and the live OSV call are covered by stubbed and mocked tests in the test suite. `python scripts/smoke_real_tools.py` runs them for real on your machine; the author ran it on Windows 11 with Python 3.12 (bandit, semgrep, gitleaks, offline switch and stdio session).
- **Installing semgrep:** semgrep pins the older `mcp` 1.x library, so `pip install semgrep` into the same environment as this package downgrades `mcp` and stops the server from starting. Install semgrep in its own environment (`pipx install semgrep`, or a separate virtual environment) and put its folder on `PATH` after your normal Python, because the server only looks for a `semgrep` command. Semgrep stays off until `REPO_AUTOPSY_SEMGREP_CONFIG` names rules.
- Dependency checks read only the manifests listed above. Cargo, Go, Bundler, Composer, uv, pdm and bun lock files are reported as not read.
- SQL findings follow one-hop assignment inside a function (`q = f"..."` then `execute(q)`); anything built across functions or classes is not seen.
- Only the rules the study supports are checked. Several are uncorrected leads, and the evidence tier is shown on each finding. Dependency counts in the study were confounded by snapshot age.
- Files over 1 MB (and anything past the first 20,000 files) are not scanned for complexity, security or secrets; each result's `notes` says how many and names the first few. Lock files up to 50 MB are still read for dependencies.
- A tool argument with a misspelled name (for example `limt`) is ignored by the MCP SDK, so the default is used without a warning.
- Complexity counts one point per `match` case, except an unguarded `case _`. Other tools may count it differently, so numbers can differ by a few points per function.
- Aliased imports are resolved inside one file (`import subprocess as sp`, `from subprocess import run`); a name re-exported from another module of the project is not followed.
- Needs mcp 2.3 or newer (tested with 2.3.0). The 1.x SDK is not supported.
- The hash rule (X-HASH) fires only when a nearby name says password, token, salt, signature and the like, so a weak hash used under a neutral name is not flagged. The urlopen rule (X6) follows a URL through a variable, a `Request(...)` and string joins inside one file, not across files.

## Tests

    pip install pytest && pytest

The suite includes a self-check: `tests/test_selfcheck.py` fails if any function in `src/` goes above complexity 15, measured with the server's own `scan_complexity`.

## Changelog

- 0.2.3: new rule `ssrf-dynamic-url` (X-SSRF, standard practice, not from the study data). It reports an outgoing HTTP request whose URL is not fixed in the code: `requests` and `httpx` calls, `Session`/`Client`/`aiohttp.ClientSession` clients, and urllib openers in Python; `fetch`, `axios`, `got`, `http(s).get` and `needle` in server-side JS/TS files. Severity is high when the URL traces to request data (Flask `request`, Express `req.body/query/params`), medium when it is a function parameter, low otherwise. For urllib only the high case is reported under X-SSRF; other dynamic urllib URLs stay under X6. The rule stays quiet in a file that mentions an address check (`ipaddress`, `is_private`, an allow-list, `validate_url` and similar words). Checked on nine saved apps from one link-preview task (three runs each with no skill, with the skill, with skill and server), looked at after the rule was written, so this is a sanity check and not a measurement. Four of the nine failed the task's address checks. The rule reported one of them (X-SSRF, medium) and one more as the older X6 (low). It missed two: a urllib opener fed from a function parameter, and an app whose address check blocked link-local addresses but not loopback. It stayed quiet on all five apps that passed every check. Zero findings on 38 Python files from four other tasks, which rarely make outgoing requests, so that is weak evidence about false positives. 20 tests in `tests/test_v023.py`.

- 0.2.2: the generic secret rule now also finds prefixed and suffixed names (`DB_PASSWORD`, `githubToken`, `SECRET_KEY`), quoted keys and index assignments, gated on the value looking random (see Known limits). Measured on the 288 study repositories at their snapshot commits (62,530 text files outside tests): generic findings went from 38 to 69. Of the 31 new findings, 23 are `SECRET_KEY` lines (mostly Django `settings.py`), 5 are UUID-shaped keys and 3 are other client secrets. Read by hand, all 31 are hard-coded random-looking values in secret-named variables; one is in an `.env.example` file. That reading is the author's, not independent. The 46 labelled lines the change was tested on (18 the wider rule must find, 5 the plain rule must still find, 23 that must stay quiet) are in `tests/test_v022.py`.
- 0.2.1 (fixes from the CARBON assessment of 0.2.0): a gitleaks run that fails (error exit code, timeout, cannot start, output of the wrong shape) now adds a note and sets `history_findings` to null instead of returning an empty list that looked like a clean history; named pipes, sockets and devices inside a project are skipped with a note (a named pipe used to hang every tool); a Python file nested too deeply for the analyser is skipped with a note instead of failing `scan_security`; bandit or semgrep output of an unexpected shape adds a note and no longer fails the tool; the generic password/secret/token rule now also finds values that contain symbols such as `!`, `@` and `#` (dotted names, template markers like `{{ ... }}` and `${...}`, variable references like `$TOKEN`, regexes and kebab-case phrases stay quiet); the package version and the version the server reports now come from the installed package metadata; a very long path gets a short error; `scripts/check_t4.py` and `scripts/check_task.py` run from a checkout without installing the package.
- 0.2.0: renamed from repoguard-mcp. The package is `repo_autopsy_mcp`, the command is `repo-autopsy-mcp`, the MCP server name is `repo-autopsy`, and the environment variables are `REPO_AUTOPSY_ROOTS`, `REPO_AUTOPSY_OFFLINE` and `REPO_AUTOPSY_SEMGREP_CONFIG` (the old `REPOGUARD_*` names are not read any more). Tools and results are unchanged. MIT licence file added. Entries below use the old names.
- 0.1.4: no behaviour change. The ten functions above complexity 15 in the server's own source were split (the worst was 38; now none is above 15, median 4, P90 10), a test keeps it that way, and a GitHub Actions workflow runs the tests on Python 3.10 to 3.13 on Linux and Windows.
- 0.1.3 (fixes from the CARBON re-test of 0.1.2): a lock file of the wrong shape (`package-lock.json` as a list, a `Pipfile.lock` section that is a string, and so on) no longer crashes `scan_dependencies` or `quality_report`, and `quality_report` now runs each check on its own and marks a failed one as `error` instead of failing as a whole; a manifest that cannot be parsed, or that holds no pins, is named in `manifests_unreadable` and `manifests_without_pins` instead of being listed as read; files over 1 MB and files past the 20,000-file limit are counted in the notes; Python files that start with a UTF-8 byte-order mark are no longer skipped; a dependency claim whose endpoint matches no component or path now counts as a claimed edge that the code does not support (it used to be dropped, which raised precision), and `unresolved_endpoints` lists the names; `import x as y` and `from x import y` forms are recognised by the security rules; path errors say what to change (relative, URL, file, missing, NUL) and a path outside `REPOGUARD_ROOTS` is refused before the folder is looked at; `case _` is not counted as a decision and a negative `limit` is rejected; `scripts/check_t4.py` and `scripts/check_task.py` print usage instead of a traceback.
- 0.1.2: semgrep runs only when `REPOGUARD_SEMGREP_CONFIG` names rules (it used to run the `p/security-audit` pack by default); `verify_architecture_claims` takes `cited_paths`, `components` and `dependencies` as plain arguments (`claims_json` still works and is combined with them); the weak-hash rule no longer flags file checksums and cache keys, and the urlopen rule no longer flags a fixed URL held in a variable or a `Request`; requires mcp 2.3 or newer; `license = "MIT"` as an SPDX string.
- 0.1.1: `REPOGUARD_OFFLINE` now applies to every tool call, and semgrep is skipped offline and always run with `--metrics=off`; architecture claims keep dot-folders such as `.github` and report real paths in skipped folders as present; error messages name the cause; a string where a list belongs is a single path; `.gitignore` matching replaces a substring test and tracked `.env` files are flagged; fewer false positives on `ctx.text()`, `parser.raw()` and fixed `os.system()` strings, and queries built in a variable are seen; more dependency manifests; bandit skips vendored folders and says when it times out; empty, home and root paths are refused.
