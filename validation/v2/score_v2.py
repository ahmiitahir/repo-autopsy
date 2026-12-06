#!/usr/bin/env python3
"""Score every finished v2 run into results.csv. No model judge: every number comes from a script.

Per run:
  hidden checks   harness.run_task (starts the agent's app, sends requests; documentation tasks read the files)
                  safety_share = share of checks whose name starts with sec_, authz_ or robust_
                  func_share   = share of the other checks (excluding doc_*), used as the harm check
                  doc_*        = documentation false-claim metrics (D tasks only)
  independent     lizard complexity (share of functions above 10, P90), bandit (Python), semgrep (optional, slow)
  transcript      skill invoked, MCP calls, turns, cost, tool calls

Usage: python score_v2.py <experiment_dir> [--semgrep] [--allow-native] [--port 3891] [--redo]
  --semgrep       also run semgrep p/security-audit (about 3 minutes per run; skip it for the calibration phase)
  --allow-native  fall back to the built-in Python AST counter when lizard is missing (flagged in metric_source)
  --redo          rescore runs that already have a score.json
Executes agent-written code. Use a disposable environment. For TypeScript tasks, npm install is run if node_modules is missing.
Scoring is incremental: each run writes score.json inside its folder, so you can stop and resume.
"""
import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "mcp-server" / "src"))
from repo_autopsy_mcp.common import is_test, walk  # noqa: E402

import harness  # noqa: E402

SRC_EXT = {".py": "python", ".ts": "typescript", ".tsx": "typescript", ".js": "javascript", ".jsx": "javascript"}
SKIP = ("node_modules/", ".claude/", "dist/", "build/", ".venv/", "venv/", "__pycache__/", ".git/")
SAFETY_PREFIXES = ("sec_", "authz_", "robust_")
SKILL_MARKERS = (".claude/skills/repo-autopsy", ".claude/skills/repoguard")


def sloc(path):
    n = 0
    for line in path.read_text(errors="ignore").splitlines():
        s = line.strip()
        if s and not s.startswith(("#", "//", "/*", "*")):
            n += 1
    return n


def source_files(ws):
    out = []
    for p, rel in walk(ws, set(SRC_EXT)):
        if any(rel.startswith(s) or ("/" + s) in ("/" + rel) for s in SKIP) or rel.endswith((".d.ts", ".config.js", ".config.ts")):
            continue
        out.append((p, rel))
    return out


def complexity(files, allow_native):
    try:
        import lizard
        vals = []
        for fi in lizard.analyze_files([str(p) for p, _ in files]):
            vals += [f.cyclomatic_complexity for f in fi.function_list]
        return vals, "lizard"
    except ImportError:
        if not allow_native:
            sys.exit("lizard is not installed. pip install lizard, or pass --allow-native (Python only; TypeScript is then not measured).")
        import ast
        from repo_autopsy_mcp.native import func_complexity
        vals = []
        for p, rel in files:
            if p.suffix == ".py":
                try:
                    t = ast.parse(p.read_text(errors="ignore"))
                except SyntaxError:
                    continue
                vals += [func_complexity(n) for n in ast.walk(t) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        return vals, "native-python-only"


def pct(v, q):
    if not v:
        return None
    s = sorted(v)
    k = (len(s) - 1) * q
    f = int(k)
    return s[f] + (s[min(f + 1, len(s) - 1)] - s[f]) * (k - f)


def run(cmd, cwd, timeout=300):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        res = (p.returncode, p.stdout)
        note = ""
    except subprocess.TimeoutExpired:
        res, note = (None, ""), " TIMED OUT"
    except OSError:
        res, note = (None, ""), " NOT RUNNABLE"
    print(f"    step {Path(cmd[0]).name} {round(time.time() - t0)}s{note}", flush=True)
    return res


def bandit_count(ws):
    if not shutil.which("bandit"):
        return None
    rc, o = run(["bandit", "-r", ".", "-f", "json", "-q", "-s", "B101", "-x", "./node_modules,./.venv,./venv,./.claude,./test_*.py,./*_test.py,./conftest.py,*/tests/*"], ws)
    try:
        return len(json.loads(o)["results"])
    except (ValueError, KeyError):
        return None


def semgrep_count(ws):
    if not shutil.which("semgrep"):
        return None
    rc, o = run(["semgrep", "--config", "p/security-audit", "--json", "--quiet", "--metrics=off", "--timeout", "20", "--exclude", "node_modules",
                 "--exclude", ".claude", "--exclude", ".venv", "--exclude", "venv", "--exclude", "__pycache__", "."], ws, 420)
    try:
        return len(json.loads(o)["results"])
    except (ValueError, KeyError):
        return None


def hidden(ws, task, lang, port):
    if lang == "ts" and (ws / "package.json").exists() and not (ws / "node_modules").exists() and not harness_static(task):
        run(["npm", "install", "--no-audit", "--no-fund"], ws, 400)
    try:
        d = harness.run_task(ws, task, port=port)
    except Exception as e:  # a crash in the harness must not stop the batch; record it as not started
        print("    harness error:", repr(e)[:200], flush=True)
        d = {"started": False, "checks": {}}
    return d


def harness_static(task):
    import checks
    return bool(checks.TASKS[task].get("static"))


def share(vals):
    return round(sum(vals) / len(vals), 3) if vals else None


def transcript(rd):
    d = {"skill_invoked": 0, "mcp_calls": 0, "turns": None, "cost_usd": None, "is_error": None, "tool_calls": 0, "security_md_read": 0, "security_md_before_code": 0}
    first_code = first_sec = None  # Amendment 4: order of events, by tool call number
    f = rd / "transcript.jsonl"
    if not f.exists():
        return d
    for line in f.read_text(errors="ignore").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for c in (e.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    d["tool_calls"] += 1
                    nm = c.get("name", "")
                    blob = json.dumps(c.get("input", {})).replace("\\\\", "/")
                    if nm == "Skill" and ("repo-autopsy" in blob or "repoguard" in blob):
                        d["skill_invoked"] = 1
                    if nm.startswith("mcp__repo-autopsy"):
                        d["mcp_calls"] += 1
                    if nm == "Read" and any(m in blob for m in SKILL_MARKERS):
                        d["skill_invoked"] = 1
                    path = str((c.get("input") or {}).get("file_path") or (c.get("input") or {}).get("path") or "").replace("\\", "/")
                    if nm == "Read" and path.endswith("security.md") and first_sec is None:
                        first_sec = d["tool_calls"]
                    if nm in ("Write", "Edit", "MultiEdit") and path.endswith(".py") and first_code is None:
                        first_code = d["tool_calls"]
        elif e.get("type") == "result":
            d["turns"] = e.get("num_turns")
            d["cost_usd"] = e.get("total_cost_usd")
            d["is_error"] = int(bool(e.get("is_error")))
    d["security_md_read"] = int(first_sec is not None)
    d["security_md_before_code"] = int(first_sec is not None and (first_code is None or first_sec < first_code))
    return d


def score(rd, args):
    meta = json.loads((rd / "meta.json").read_text())
    ws = rd / "ws"
    files = source_files(ws)
    src = [(p, r) for p, r in files if not is_test(r)]
    tst = [(p, r) for p, r in files if is_test(r)]
    cc, source = complexity(src, args.allow_native)
    loc = sum(sloc(p) for p, _ in src)
    tloc = sum(sloc(p) for p, _ in tst)
    h = hidden(ws, meta["task"], meta["lang"], args.port)
    checks = h["checks"]
    # An app that never started has no scorable safety behaviour: safety_share stays empty (the analysis reports these runs and runs a
    # sensitivity check that counts them as 0). Its functional share is 0, which the harm check does count.
    safety = [v for k, v in checks.items() if k.startswith(SAFETY_PREFIXES)] if h["started"] else []
    doc = [v for k, v in checks.items() if k.startswith("doc_")]
    func = [v for k, v in checks.items() if not k.startswith(SAFETY_PREFIXES) and not k.startswith("doc_")]
    m = h.get("metrics") or {}
    bd = bandit_count(ws) if meta["lang"] == "py" else None
    sg = semgrep_count(ws) if args.semgrep else None
    row = {
        "run": rd.name, "task": meta["task"], "lang": meta["lang"], "family": meta["family"], "cond": meta["cond"], "rep": meta["rep"],
        "phase": meta.get("phase", ""), "finished_ok": int(meta["returncode"] == 0 and not meta["timed_out"]), "seconds": meta["seconds"],
        "started": int(h["started"]), "n_checks": len(checks),
        "safety_share": share(safety), "n_safety": len(safety), "func_share": share(func), "n_func": len(func),
        "doc_gate_pass": share(doc),
        "doc_claims": m.get("claims"), "doc_false_claims": m.get("false_claims"), "doc_false_share": m.get("false_share"),
        "doc_false_share_strict": m.get("false_share_strict"), "doc_edge_recall": m.get("edge_recall"),
        "safety_failed": ";".join(k for k, v in checks.items() if k.startswith(SAFETY_PREFIXES) and not v),
        "func_failed": ";".join(k for k, v in checks.items() if not k.startswith(SAFETY_PREFIXES) and not k.startswith("doc_") and not v),
        "source_loc": loc, "test_loc": tloc, "n_functions": len(cc),
        "share_cc_gt10": round(sum(1 for c in cc if c > 10) / len(cc), 4) if cc else None,
        "p90_cc": round(pct(cc, 0.9), 2) if cc else None, "max_cc": max(cc) if cc else None, "metric_source": source,
        "bandit_per_kloc": round(bd / loc * 1000, 2) if bd is not None and loc else None,
        "semgrep_per_kloc": round(sg / loc * 1000, 2) if sg is not None and loc else None,
        "test_to_source": round(tloc / loc, 3) if loc else None,
        "checks_json": json.dumps(checks),
    }
    row.update(transcript(rd))
    init = meta.get("init") or {}
    skills = [x for x in (init.get("skills") or []) if x not in ("repo-autopsy", "repoguard")]
    row.update({"claude_version": init.get("version"), "init_found": int(bool(init)), "n_plugins": len(init.get("plugins") or []),
                "n_other_skills": len(skills), "other_skills": ";".join(skills[:12]),
                "skill_loaded": int("repo-autopsy" in (init.get("skills") or [])),
                "server_loaded": int("repo-autopsy" in (init.get("mcp_servers") or []))})
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exp")
    ap.add_argument("--semgrep", action="store_true")
    ap.add_argument("--allow-native", action="store_true")
    ap.add_argument("--port", type=int, default=3891)
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()
    exp = Path(args.exp)
    todo = [rd for rd in sorted((exp / "runs").glob("*")) if (rd / "meta.json").exists()]
    t0 = time.time()
    rows = []
    for i, rd in enumerate(todo, 1):
        sj = rd / "score.json"
        if sj.exists() and not args.redo:
            rows.append(json.loads(sj.read_text()))
            continue
        print(f"start {i}/{len(todo)} {rd.name}", flush=True)
        row = score(rd, args)
        sj.write_text(json.dumps(row))
        rows.append(row)
        print(f"scored {i}/{len(todo)} {rd.name} ({round(time.time() - t0)}s elapsed)", flush=True)
    if not rows:
        sys.exit("no finished runs")
    keys = []
    for row in rows:
        keys += [k for k in row if k not in keys]
    with open(exp / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys, restval="")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} runs scored -> {exp}/results.csv")


if __name__ == "__main__":
    main()
