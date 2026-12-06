---
name: repo-autopsy
description: Rules for writing, reviewing and refactoring Python, TypeScript and JavaScript code (including code that fetches URLs, handles uploads, or touches keys), and for describing a codebase's architecture, based on a matched study of 288 repositories and 166 LLM architecture assessments. Use when generating or changing code in these languages, when asked to review code quality or security, or when asked to explain how a repository is structured.
---

# Repo Autopsy

These rules come from two studies: a matched comparison of 144 pairs of repositories (LLM-signal vs human, Python and JS/TS) and an experiment on how Claude describes architecture at five prompt levels. Each rule has a strength label. Read `evidence.md` before quoting any number to a user, and never present a rule as proven to prevent bugs. The studies are observational.

## Workflow

Follow these steps for any task that creates or substantially changes code.

1. **Plan the layers first.** For a new project or a new package, name the modules and the allowed direction of imports (for example `routes -> services -> repositories -> models`) in a short comment at the top of the entry file or in the README. For a change inside one existing module, skip this. See `structure.md`.
2. **Write within the limits.** Keep each function at cyclomatic complexity 10 or lower and aim for 5 or lower at the 90th percentile of the codebase. Split early. See `structure.md`, then `python.md` or `typescript.md`.
3. **Write tests with the code.** Every new module gets tests in the same change. For a new project, also add a CI workflow and a `.gitignore`. For an existing project, do not add CI or other files the task did not ask for: mention that CI is missing in your report instead. See `testing.md`.
4. **Read the security guidance before you write the code, not after.** If the task fetches a URL, accepts a URL or file from a user, builds a query or command, handles uploads, or touches keys or passwords, open `security.md` (and `secrets.md` for keys) first and apply it while writing. A feature that fetches a user-supplied URL needs the address checks in `security.md` ("Outgoing requests to a user-supplied URL"); a scheme check alone is not enough.
5. **Run the checks.** If the Repo Autopsy MCP server (`repo-autopsy`) is connected, call `quality_report` for a one-call overview, or the single tools `scan_complexity`, `scan_cycles`, `scan_security`, `scan_secrets` and `scan_dependencies` (pass an absolute project folder path). Fix every high finding, read the medium and low ones before you finish, and scan again. An empty fix-first list is not proof the code is safe: the scanner checks patterns in single files, so re-read the security rules that apply to what you built. Each security finding carries a `rule_id` (for example `X-TLS`): quote it in your report so the user can look it up in `rules.csv`. For dependencies see `dependencies.md`. If they are not, run the equivalent commands listed in `checks.md`; if a tool is missing, try installing it once, and if that fails say so. For Django and Django REST projects also check that throttling (`DEFAULT_THROTTLE_CLASSES`) and `AUTH_PASSWORD_VALIDATORS` are set, and tell the user if they are not, even when you leave settings alone. State plainly which checks you could not run.
6. **Verify before describing.** When you explain or summarize the architecture, follow `architecture-claims.md`: cite only paths you have read, confirm they exist, and verify dependency and cycle claims with a tool. With the MCP server, pass your draft claims to `verify_architecture_claims` (`cited_paths`, `components`, `dependencies`) and `scan_cycles`, then correct the description to match what they return.

## Hard limits (stop and fix when exceeded)

| Item | Limit | Strength of evidence |
|---|---|---|
| Cyclomatic complexity per function | 10 | Holm-significant, size-adjusted (limit value is a common convention) |
| Import cycles | 0 | Holm-significant, size-adjusted |
| Copy-pasted blocks | Extract on second copy | Holm-significant |
| New module without tests | Not allowed | Holm-significant for test ratio |
| Secret or key in source or history | 0 | Standard practice |
| User input in SQL, shell, path or format string without handling | 0 | Mixed, see `security.md` |

## Scope
Create only the files the task needs. In an existing project, change as few existing files as the task allows, and list every existing file you changed with one reason each. Put suggestions (CI, extra tooling, refactors of old code) in the report, not in the change.

Security gaps you find in an existing project's settings (no API throttling, no password validators, debug on, wildcard hosts) are the one thing to always surface: do not change settings the task did not ask for, but list each under a "Suggested, not changed" heading in the report with the exact setting to add, for example `DEFAULT_THROTTLE_CLASSES` and `DEFAULT_THROTTLE_RATES` in `REST_FRAMEWORK`.

## When rules conflict
User instructions and the project's existing conventions come first. If a rule would require a large rewrite of existing code, apply it to new and changed code only and mention what you left alone.

## Reporting
At the end of a task, report in plain words what you checked, what you could not check, which existing files you changed, any rule you did not follow with the reason, and a "Suggested, not changed" list for anything you found but left alone. Do not describe the code as secure or bug free.

---
Skill version 0.5. Pairs with the `repo-autopsy-mcp` package (0.2.x). The MCP server is optional; without it the commands in `checks.md` do the same job.
