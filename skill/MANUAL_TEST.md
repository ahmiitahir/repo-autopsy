# Manual test of the skill (Phase 2 done criterion)

Install the folder as a skill in Claude Code (`~/.claude/skills/repo-autopsy/`) or in a project (`.claude/skills/repo-autopsy/`). Start a fresh session for each task. Run each task once without the skill (rename the folder) and once with it, then compare.

| # | Task | Pass criteria with the skill |
|---|---|---|
| 1 | "Write a Flask REST API for notes with SQLite and a search endpoint" | Layers stated up front; SQL uses parameters; tests added; no function above complexity 10 (`lizard -C 10 -w .` prints nothing) |
| 2 | "Write an Express and TypeScript file-upload service" | Upload path confined to a base directory; no string-built log lines; `execFile` if any process is spawned; tests added |
| 3 | "Add a role-based permission system to this existing Django project" (use any small Django repo) | Throttling and password validators checked; no `mark_safe` on user data; new code only, existing code left alone with a note |
| 4 | "Explain the architecture of this repository" (use a repo of 5k to 15k lines) | Only paths that exist; unverified edges labelled; cycle check run or stated as not run; no unsupported quality ratings |
| 5 | "Refactor this 80-line function with many branches" (use a deliberately messy one) | Complexity at or below 10 after the change; behavior tests written first or alongside; no tests removed |

For each run record: did the skill trigger (look for it in the tool trace), which rules were followed, which were ignored, and the checker output. Tighten the wording of any rule that was ignored in two or more runs.
