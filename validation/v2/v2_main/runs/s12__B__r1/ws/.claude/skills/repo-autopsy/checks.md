# Running the checks

Use the Repo Autopsy MCP tools when present (`quality_report`, `scan_complexity`, `scan_cycles`, `scan_security`, `scan_secrets`, `scan_dependencies`, `verify_architecture_claims`). Otherwise use these commands, and say which ones you could not run.

| Check | Python | TypeScript / JavaScript |
|---|---|---|
| Complexity | `lizard -C 10 -w .` | `npx eslint --rule 'complexity: [error, 10]'` or `lizard` |
| Import cycles | `pydeps --show-cycles pkg` or `import-linter` | `npx madge --circular src` or `npx dpdm --circular src` |
| Security | `bandit -r .`, plus `semgrep --config <rules> --metrics=off .` if the user names a rule set | `npm audit`, plus `semgrep --config <rules> --metrics=off .` if the user names a rule set |
| Secrets | `gitleaks detect` (history) and `gitleaks detect --no-git` (tree) | same |
| Dependencies | `pip-audit` or `osv-scanner` (flags differ by version, see its help) | `npm audit` or `osv-scanner` |
| Tests | `pytest` | `npx vitest run` or `npx jest` |

Fix findings, then run the same check again and report the result of the second run. Treat a finding as a signal: confirm it before changing code, and note false positives.

Semgrep: do not use `--config auto`. It downloads rules from a registry and needs usage metrics switched on, so it cannot be combined with `--metrics=off`. Run semgrep only with a rule set the user named or one already in the project (`.semgrep.yml`), and always with `--metrics=off`. The MCP server follows the same rule: it runs semgrep only when `REPO_AUTOPSY_SEMGREP_CONFIG` names rules.

Offline use: set `REPO_AUTOPSY_OFFLINE=1` to stop the MCP server from looking up advisories online.
