#!/usr/bin/env python3
"""Phase 4 v2 runner: headless Claude Code sessions, one fresh empty folder per run.

Conditions: A = no skill, B = skill, C = skill + MCP server.
Phases:
  pilot        s5, r3, d1 x A,B,C x 1 repeat = 9 runs. Check flags, skill use, server calls, hidden checks, cost and time.
  calibration  every candidate task x condition A only x 2 repeats (34 runs). Used only to choose the tasks (select_tasks.py).
  main         the selected tasks x A,B,C x 3 repeats (about 108 runs). Needs selection.json.
Finished runs are skipped, so you can stop and resume. Order is shuffled with a fixed seed.

SAFETY: the agent runs shell commands and writes files. Use a disposable environment (WSL, a VM or a container) with no secrets in it.

Examples:
  python run_v2.py --phase pilot --dry-run
  python run_v2.py --phase pilot
  python run_v2.py --phase calibration --workers 2
  python run_v2.py --phase main --selection selection.json --workers 2
"""
import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # the folder that holds skill/ and mcp-server/
SKILL_NAME = "repo-autopsy"
SERVER_NAME = "repo-autopsy"
ALLOWED_TOOLS = "Bash,Read,Write,Edit,Glob,Grep,Skill,mcp__repo-autopsy"
REQUIRED_FLAGS = ["--output-format", "--verbose", "--allowedTools", "--mcp-config", "--strict-mcp-config", "--model", "--permission-mode"]
PILOT_TASKS = ["s5", "r3", "d1"]
PHASES = {"pilot": ("A,B,C", 1), "calibration": ("A", 2), "main": ("A,B,C", 3)}
lock = threading.Lock()
FLAGS = {"max_turns": False, "isolate": False}


def log(*a):
    with lock:
        print(datetime.now().strftime("%H:%M:%S"), *a, flush=True)


def preflight(claude, skill_dir, server_dir, conds, allow_user_skill, config_dir=None):
    exe = shutil.which(claude) or claude
    try:
        h = subprocess.run([exe, "--help"], capture_output=True, text=True, timeout=60).stdout
        version = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        sys.exit(f"Cannot run '{claude} --help': {e}")
    missing = [f for f in REQUIRED_FLAGS if f not in h]
    if missing or not ("--print" in h or "-p," in h):
        sys.exit("This Claude Code version does not list these flags: " + ", ".join(missing or ["--print"]) + ". Update Claude Code or edit run_v2.py.")
    FLAGS["max_turns"] = "--max-turns" in h
    FLAGS["isolate"] = "--setting-sources" in h
    if not FLAGS["max_turns"]:
        log("note: --max-turns is not listed by this Claude Code version; the per-run --timeout is the only cap")
    if not FLAGS["isolate"]:
        log("WARNING: --setting-sources is not listed; user-level settings may leak into the runs. Check ~/.claude before continuing.")
    head = (skill_dir / "SKILL.md").read_text(errors="ignore")[:400] if (skill_dir / "SKILL.md").exists() else ""
    if f"name: {SKILL_NAME}" not in head:
        sys.exit(f"{skill_dir}/SKILL.md is missing or is not the '{SKILL_NAME}' skill (expected 'name: {SKILL_NAME}' in its header).")
    if "C" in conds:
        env = {**os.environ, "PYTHONPATH": str(server_dir / "src")}
        r = subprocess.run([sys.executable, "-c", "import repo_autopsy_mcp.server"], capture_output=True, text=True, env=env)
        if r.returncode:
            sys.exit("Condition C needs the server importable with this Python (pip install mcp, and check --server-dir):\n" + r.stderr[-400:])
    if config_dir:
        cd = Path(config_dir)
        if not ((cd / ".credentials.json").exists() or (cd / ".claude.json").exists()):
            sys.exit(f"--config-dir {cd} has no login. Copy ~/.claude/.credentials.json and ~/.claude.json into it (see README), then try again.")
        # Claude Code writes its own bundled plugins (`cc-plugin-*`, marked `_builtin`) into `plugins/store` on first start; those are the accepted baseline.
        # `plugin-directory-cache*.json` is a listing Claude Code caches on its own; it installs nothing. Anything else in there (an installed or synced plugin of the account) would leak into condition A, so refuse it.
        extra = [p for p in (cd / "plugins").rglob("*") if p.is_file() and "_builtin" not in p.name and not p.name.startswith("plugin-directory-cache")] if (cd / "plugins").exists() else []
        if extra:
            sys.exit(f"--config-dir {cd} contains plugins that are not Claude Code's own: {[str(p.relative_to(cd)) for p in extra[:5]]}. Move {cd / 'plugins'} away and try again.")
    home = Path(config_dir) if config_dir else Path.home() / ".claude"
    hits = [p for p in (home / "skills" / "repo-autopsy", home / "skills" / "repoguard") if p.exists()]
    if hits and not allow_user_skill:
        sys.exit("The skill is installed at user level (" + ", ".join(map(str, hits)) + "). Condition A would not be skill-free. Remove it during the experiment or pass --allow-user-skill.")
    return exe, version


def setup(ws, cond, skill_dir, server_dir):
    cfg = {"mcpServers": {}}
    if cond in ("B", "C"):
        shutil.copytree(skill_dir, ws / ".claude" / "skills" / SKILL_NAME, ignore=shutil.ignore_patterns("MANUAL_TEST.md", "__pycache__"))
    if cond == "C":
        cfg["mcpServers"][SERVER_NAME] = {"command": sys.executable, "args": ["-m", "repo_autopsy_mcp.server"],
                                          "env": {"PYTHONPATH": str(server_dir / "src"), "REPO_AUTOPSY_ROOTS": str(ws), "REPO_AUTOPSY_OFFLINE": "1"}}
    cfgp = ws.parent / (ws.name + ".mcp.json")  # kept outside the workspace so the agent does not see it
    cfgp.write_text(json.dumps(cfg))
    return cfgp


def session_init(transcript):
    """What the session says it loaded (Claude Code's init event): version, folder, plugins, skills, MCP servers. Used to prove each run was isolated."""
    try:
        for line in open(transcript, encoding="utf-8", errors="ignore"):
            if '"init"' not in line:
                continue
            e = json.loads(line)
            if e.get("type") != "system" or e.get("subtype") != "init":
                continue
            names = lambda xs: [x.get("name") if isinstance(x, dict) else str(x) for x in (xs or [])]
            return {"version": e.get("claude_code_version"), "cwd": e.get("cwd"), "model": e.get("model"), "api_key_source": e.get("apiKeySource"),
                    "plugins": names(e.get("plugins")), "skills": names(e.get("skills")), "mcp_servers": names(e.get("mcp_servers")), "n_tools": len(e.get("tools") or [])}
    except (OSError, ValueError):
        pass
    return None


def one_run(job, args, exe):
    task, cond, rep = job
    name = f"{task['id']}__{cond}__r{rep}"
    rd = Path(args.out) / "runs" / name
    if (rd / "meta.json").exists():
        return "skip"
    if rd.exists():
        shutil.rmtree(rd)
    ws = rd / "ws"
    ws.mkdir(parents=True)
    cfgp = setup(ws, cond, Path(args.skill_dir), Path(args.server_dir))
    cmd = [exe, "-p", "--model", args.model, "--output-format", "stream-json", "--verbose",
           "--permission-mode", "acceptEdits", "--allowedTools", ALLOWED_TOOLS, "--strict-mcp-config", "--mcp-config", str(cfgp)]
    if FLAGS["max_turns"]:
        cmd += ["--max-turns", str(args.max_turns)]
    if FLAGS["isolate"] and not args.no_isolate:
        cmd += ["--setting-sources", "project"]
    (rd / "prompt.txt").write_text(task["prompt"])
    t0 = time.time()
    rc, timed_out = None, False
    with open(rd / "transcript.jsonl", "w", encoding="utf-8") as out, open(rd / "stderr.txt", "w", encoding="utf-8") as err:
        try:
            env = {**os.environ, "CLAUDE_CONFIG_DIR": args.config_dir} if args.config_dir else None
            p = subprocess.run(cmd, input=task["prompt"], text=True, stdout=out, stderr=err, cwd=ws, timeout=args.timeout, env=env)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
    meta = {"task": task["id"], "lang": task["lang"], "family": task["family"], "cond": cond, "rep": rep, "returncode": rc, "timed_out": timed_out,
            "seconds": round(time.time() - t0, 1), "finished": datetime.now(timezone.utc).isoformat(), "model": args.model, "phase": args.phase,
            "init": session_init(rd / "transcript.jsonl")}
    if rc not in (0, None) and not timed_out and meta["seconds"] < 30:
        log(f"{name} FAILED rc={rc} after {meta['seconds']}s, not recorded as done; see {rd / 'stderr.txt'}")
        return "failed"
    (rd / "meta.json").write_text(json.dumps(meta))
    log(f"{name} rc={rc} {meta['seconds']}s" + (" TIMEOUT" if timed_out else ""))
    return "done"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phase", required=True, choices=list(PHASES))
    ap.add_argument("--claude", default="claude")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--out", default=None, help="default: v2_<phase>")
    ap.add_argument("--tasks", default=None, help="comma-separated ids (overrides the phase default)")
    ap.add_argument("--selection", default=None, help="selection.json from select_tasks.py (main phase)")
    ap.add_argument("--conditions", default=None)
    ap.add_argument("--repeats", type=int, default=None)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=60)
    ap.add_argument("--timeout", type=int, default=1800, help="seconds per run")
    ap.add_argument("--seed", type=int, default=20261204)
    ap.add_argument("--skill-dir", default=str(ROOT / "skill"))
    ap.add_argument("--server-dir", default=str(ROOT / "mcp-server"))
    ap.add_argument("--config-dir", default=None, help="a clean Claude config folder (CLAUDE_CONFIG_DIR) holding only the login; keeps your plugins, skills and connectors out of the runs")
    ap.add_argument("--no-isolate", action="store_true", help="do not pass --setting-sources project")
    ap.add_argument("--allow-user-skill", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and exit")
    args = ap.parse_args()
    conds_default, reps_default = PHASES[args.phase]
    args.conditions = args.conditions or conds_default
    args.repeats = args.repeats or reps_default
    if args.config_dir:
        args.config_dir = str(Path(args.config_dir).expanduser().resolve())
    args.out = str(Path(args.out or f"v2_{args.phase}").resolve())
    args.skill_dir = str(Path(args.skill_dir).resolve())
    args.server_dir = str(Path(args.server_dir).resolve())
    tasks = json.load(open(HERE / "tasks_v2.json"))
    if args.tasks:
        keep = args.tasks.split(",")
    elif args.phase == "pilot":
        keep = PILOT_TASKS
    elif args.phase == "main":
        if not args.selection:
            sys.exit("The main phase needs --selection selection.json (run select_tasks.py on the calibration results first).")
        sel = json.load(open(args.selection))
        keep = sel["selected"] + sel.get("exploratory", [])
    else:
        keep = [t["id"] for t in tasks]
    unknown = set(keep) - {t["id"] for t in tasks}
    if unknown:
        sys.exit("unknown task ids: " + ", ".join(sorted(unknown)))
    tasks = [t for t in tasks if t["id"] in set(keep)]
    jobs = [(t, c, r) for t in tasks for c in args.conditions.split(",") for r in range(1, args.repeats + 1)]
    random.Random(args.seed).shuffle(jobs)
    Path(args.out).mkdir(parents=True, exist_ok=True)
    plan = {"args": vars(args), "n_jobs": len(jobs), "order": [f"{t['id']}__{c}__r{r}" for t, c, r in jobs]}
    log(f"{args.phase}: {len(jobs)} runs planned ({len(tasks)} tasks x {args.conditions} x {args.repeats}), seed {args.seed}")
    if args.dry_run:
        print(json.dumps(plan["order"]))
        return
    exe, version = preflight(args.claude, Path(args.skill_dir), Path(args.server_dir), args.conditions, args.allow_user_skill, args.config_dir)
    plan["claude_version"] = version
    plan["python"] = sys.version.split()[0]
    plan["tools_on_path"] = {t: bool(shutil.which(t)) for t in ("bandit", "semgrep", "gitleaks", "node", "npm", "lizard")}  # same for every condition
    json.dump(plan, open(Path(args.out) / "plan.json", "w"), indent=1)
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        res = list(ex.map(lambda j: one_run(j, args, exe), jobs))
    log("finished:", {k: res.count(k) for k in set(res)})


if __name__ == "__main__":
    main()
