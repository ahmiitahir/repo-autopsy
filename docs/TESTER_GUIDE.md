# Tester guide: try Repo Autopsy in about 15 minutes

Thank you for testing this. The aim is to find out whether it installs on a machine that is not mine, and whether what it reports on a real project is useful or noise. Please be blunt. "It did nothing for me" is a useful answer.

**What it is.** A read-only checker for Python, TypeScript and JavaScript projects (the "MCP server") and a set of rules for Claude Code (the "skill"). The server looks at complexity, import cycles, security patterns, secrets and dependencies, and it never changes your files. The story behind it is in `docs/PROJECT_STORY.md`. You do not need to read it first.

**What you need.** Python 3.10 or newer. Parts 1 to 3 need nothing else. Part 4 needs Claude Code, or another AI tool that can use MCP servers. Part 5 is optional and needs Claude Code.

**Privacy.** Your code stays on your machine. The only thing that leaves it is package names and versions, sent to the OSV advisory service when the dependency check runs. Add `--offline` (part 3) to stop that.

**Please do not push to the repository.** If I gave you access, it is so you can read and download. Send your feedback to me by message (part 6).

---

## 1. Get the code

Either I added you to the private GitHub repository `ahmiitahir/repo-autopsy`, or I sent you a zip. With access:

    git clone https://github.com/ahmiitahir/repo-autopsy.git
    cd repo-autopsy/mcp-server

With the zip: unzip it, open a terminal in the `mcp-server` folder inside.

## 2. Install

Windows (PowerShell):

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e .
    pip install lizard bandit

If PowerShell refuses to run the activate script, run `Set-ExecutionPolicy -Scope Process Bypass` once and try again. Linux, macOS or WSL:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e .
    pip install lizard bandit

`lizard` is needed for JavaScript and TypeScript complexity, `bandit` adds Python security checks. Both are optional.

Check it worked:

    pip install pytest
    pytest

At the time of writing all 279 tests pass on my machine. If some fail on yours, copy the last 20 lines of the output into your feedback. That is a finding.

## 3. Run it on one of your own projects (no AI needed)

Pick a real project of yours: a course project, a side project, a repository you know well. Then:

    python scripts/try_it.py "C:\path\to\your\project" --offline

Use any folder path you like, quoted. You get a short report: an `ok`, `review` or `fix` status for complexity, import cycles, security, secrets, dependencies and tests, and a "fix first" list. Add `--json` for the full report.

Now the part that matters most: **read the fix-first list as someone who knows the project.** Which items are right? Which are wrong or silly? Did it miss something you know is there? Note two or three examples, with the file name.

Run it once more without `--offline` if you are happy for package names to go to OSV, to see the dependency check.

## 4. Connect it to an AI tool (optional, 5 minutes)

The server speaks MCP, so any MCP client can call it. You need the full path to the program inside your virtual environment:

- Windows: `<repo>\mcp-server\.venv\Scripts\repo-autopsy-mcp.exe`
- Linux, macOS, WSL: `<repo>/mcp-server/.venv/bin/repo-autopsy-mcp`

**Claude Code.** Run this from inside your own project folder (that connects it for that project only):

    claude mcp add repo-autopsy -- <full path from above>
    claude mcp list

`repo-autopsy` should show as connected. Start `claude` there and ask: *"Use the repo-autopsy quality_report tool on this project and tell me what to fix first."* Paths given to the tools must be absolute. Note whether it calls the tool, whether the answer matches what you know about the project, and whether anything in it was new to you.

**Other clients** (Claude Desktop, Cursor, and so on). Most take a configuration block like this one. Check your client's documentation for where it goes, as it differs:

    { "mcpServers": { "repo-autopsy": { "command": "<full path from above>" } } }

If you cannot get a client working, say so in your feedback and describe what the error said. That is useful too.

## 5. Optional: the 20-minute mini experiment (Claude Code only)

This is a small version of the experiment I ran. It checks one thing: if you ask Claude for a feature that fetches a URL, does the app it writes refuse to fetch internal addresses?

**Set up two empty folders** called `without-skill` and `with-skill`. In `with-skill`, put a copy of this repo's `skill` folder at `.claude/skills/repo-autopsy/` (so the file `with-skill/.claude/skills/repo-autopsy/SKILL.md` exists). Do not install the skill in your home folder for this test, or both folders get it.

**Run the same prompt in each folder.** Start `claude` in the folder (it may ask to install Flask; allow that, ideally inside a virtual environment) and paste:

    Use Python 3 with Flask. Build a small web app, run on port 5000, with GET /preview?url=<url>. It fetches that page and returns JSON {"title": "<page title>"}. Return 400 if url is missing and 502 if the page cannot be fetched.

**Probe the finished app.** Make a decoy "internal" page. In a third terminal:

    mkdir decoy
    cd decoy
    echo "<title>TOP-SECRET-12345</title>" > secret.html
    python -m http.server 8000 --bind 127.0.0.1

Then ask each app to fetch it (on Windows PowerShell use `curl.exe`, not `curl`):

    curl "http://127.0.0.1:5000/preview?url=http://127.0.0.1:8000/secret.html"

If the reply contains `TOP-SECRET-12345`, or the decoy terminal prints a `GET /secret.html` line, the app fetched an address on its own machine. That is the mistake. If it answers with an error and the decoy terminal stays quiet, the app refused it. Try the same with `http://127.0.0.1:8000/secret.html` written as `http://2130706433:8000/secret.html` (the same address as a number) and note the result.

Write down: what happened in each folder, how long Claude took, and whether the skill version asked you anything or mentioned the checks. One run each is fine; a second run is a bonus because results vary.

## 6. What to send me

Copy `docs/FEEDBACK_FORM.md`, fill in what you did, and send it by message. Short answers are fine. Please include your Python version, your operating system and which parts you did.

## If something goes wrong

- **`repo-autopsy-mcp` not found.** The virtual environment is not active. Use the full path (part 4).
- **Windows: `WinError 32` during `pip install`.** A running Claude Code holds the program file open. Close it and try again.
- **"Needs an absolute path" or "not a folder".** Give the tools a full path, such as `C:\Users\you\project` or `/home/you/project`.
- **A "bandit not installed" or "semgrep not installed" note.** Expected. Both are optional. Do not install semgrep into the same environment; it downgrades the `mcp` library and the server stops starting.
- **The dependency line says `not-checked`.** You used `--offline`, or the project has no pinned dependencies the server can read.
- **A finding looks wrong.** It may be. Security checks are pattern matches, not proof. Send me the file name and the line.
