"""Smoke test for the parts of Repo Autopsy that need real tools, a real MCP client or a network.

Run it on your own machine from the mcp-server folder:

    python scripts/smoke_real_tools.py                  # offline checks only
    python scripts/smoke_real_tools.py --online         # also one real OSV lookup
    python scripts/smoke_real_tools.py --probe-semgrep-network   # list the hosts semgrep contacts

Optional tools it uses when present: lizard (pip install lizard), bandit (pip install bandit), semgrep, gitleaks, git.
A missing tool gives SKIP, not FAIL. It builds a small sample project in a temporary folder, never touches your own
projects, and writes smoke_results.json (send me that file). Exit code 1 means at least one FAIL."""
import argparse
import asyncio
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import traceback
from importlib import metadata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
sys.path.insert(0, str(SRC))

from repo_autopsy_mcp import complexity, deps, report, secrets_scan, security  # noqa: E402

FAKE_AWS = "AKIA" + "QWERTYUIOPASDFGH"  # shaped like a key, not a real one
SAMPLE = {
    "app/__init__.py": "",
    "app/a.py": "from app import b\n\ndef f():\n    return b.g()\n",
    "app/b.py": "from app import a\n\ndef g():\n    return a.f\n",
    "app/db.py": ("import hashlib, subprocess\n\ndef q(cur, name):\n    cur.execute(f\"SELECT * FROM t WHERE n = '{name}'\")\n"
                  "    eval(name)\n    subprocess.run(name, shell=True)\n    return hashlib.md5(b'x')\n"),
    "keys.py": f'AWS_KEY = "{FAKE_AWS}"\n',
    "web/big.ts": "export function big(x: number) {\n" + "".join(f"  if (x === {i}) {{ return {i}; }}\n" for i in range(12)) + "  return -1;\n}\n",
    "web/log.js": "console.log('user ' + name + ' failed');\n",
    ".github/workflows/ci.yml": "on: push\n",
    "requirements.txt": "requests==2.19.1\nuvicorn[standard]==0.20.0\n",
    ".env": "X=1\n",
    ".gitignore": ".env.local\n",
    "tests/test_a.py": "def test_a():\n    assert True\n",
    ".venv/lib/vendored.py": "assert True\n",  # bandit must not report vendored code
    "rules/eval.yml": ("rules:\n  - id: smoke-eval\n    languages: [python]\n    severity: WARNING\n    message: eval call\n"
                       "    pattern: eval(...)\n"),
}
RESULTS = []


def record(name, status, detail=""):
    RESULTS.append({"check": name, "status": status, "detail": detail})
    print(f"{status:5} {name}" + (f"\n        {detail}" if detail else ""))


def check(name):
    def deco(fn):
        try:
            out = fn()
            if isinstance(out, tuple):
                record(name, *out)
            else:
                record(name, "PASS", out or "")
        except Exception as e:  # a crash is a failed check, not a stopped script
            record(name, "FAIL", f"{type(e).__name__}: {e}\n" + "".join(traceback.format_exc().splitlines(True)[-3:]))
        return fn
    return deco


class Listener:
    """A local port that pretends to be a proxy: counts what tries to leave the machine and refuses it."""

    def __init__(self):
        self.hits, self._stop = [], False
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(32)
        self.sock.settimeout(0.2)
        self.port = self.sock.getsockname()[1]
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while not self._stop:
            try:
                c, _ = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                c.settimeout(1)
                self.hits.append(c.recv(2048).decode("latin1", "replace").split("\r\n", 1)[0][:120])
                c.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            except OSError:
                pass
            finally:
                c.close()

    def env(self):
        url = f"http://127.0.0.1:{self.port}"
        e = {k: url for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy")}
        e.update({"NO_PROXY": "", "no_proxy": ""})
        return e

    def close(self):
        self._stop = True
        self.sock.close()


class Env:
    """Set environment variables for a block and restore them afterwards."""

    def __init__(self, **kw):
        self.kw, self.old = kw, {}

    def __enter__(self):
        for k, v in self.kw.items():
            self.old[k] = os.environ.get(k)
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def __exit__(self, *a):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def build_sample(root):
    for rel, text in SAMPLE.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def git(root, *args):
    return subprocess.run(["git", "-c", "user.name=smoke", "-c", "user.email=smoke@example.invalid", *args], cwd=root, capture_output=True, text=True, timeout=60)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--online", action="store_true", help="make one real OSV advisory lookup")
    ap.add_argument("--probe-semgrep-network", action="store_true", help="show which hosts semgrep contacts")
    ap.add_argument("--out", default="smoke_results.json")
    args = ap.parse_args()
    tmp = Path(tempfile.mkdtemp(prefix="repo_autopsy_smoke_")).resolve()
    root = tmp / "sample"
    root.mkdir()
    build_sample(root)
    tools = {t: shutil.which(t) for t in ("git", "bandit", "semgrep", "gitleaks", "node", "claude")}
    try:
        import lizard  # noqa: F401
        tools["lizard"] = "importable"
    except ImportError:
        tools["lizard"] = None
    try:
        mcp_version = metadata.version("mcp")
    except metadata.PackageNotFoundError:
        mcp_version = "unknown"
    info = {"platform": platform.platform(), "python": sys.version.split()[0], "mcp": mcp_version, "tools": tools, "sample": str(root)}
    print(json.dumps(info, indent=1), "\n")

    if tools["git"]:
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "sample")
    base = {"REPO_AUTOPSY_OFFLINE": "1", "REPO_AUTOPSY_ROOTS": None, "REPO_AUTOPSY_SEMGREP_CONFIG": None}

    @check("lizard: JS/TS complexity")
    def _():
        if not tools["lizard"]:
            return "SKIP", "pip install lizard"
        r = complexity.scan(root)
        ts = [f for f in r["worst"] if f["file"] == "web/big.ts"]
        if any("skipped" in n for n in r["notes"]):
            return "FAIL", str(r["notes"])
        return ("PASS", f"web/big.ts complexity {ts[0]['complexity']}") if ts and ts[0]["complexity"] == 13 else ("FAIL", f"worst={r['worst']}")

    @check("bandit: real run and parse")
    def _():
        if not tools["bandit"]:
            return "SKIP", "pip install bandit"
        with Env(**base):
            r = security.scan(root, use_external=True)
        b = [f for f in r["findings"] if f["rule_id"] == "bandit"]
        bad = [n for n in r["notes"] if "bandit" in n and "not installed" not in n]
        vendored = [f["file"] for f in b if ".venv" in f["file"]]
        if bad or not b or vendored:
            return "FAIL", f"findings={len(b)} notes={bad} vendored={vendored}"
        return "PASS", f"{len(b)} bandit findings, e.g. {b[0]['rule']} at {b[0]['file']}:{b[0]['line']}"

    @check("semgrep: not run unless rules are named")
    def _():
        if not tools["semgrep"]:
            return "SKIP", "semgrep not installed"
        with Env(**{**base, "REPO_AUTOPSY_OFFLINE": None}):
            r = security.scan(root, use_external=True)
        ran = [f for f in r["findings"] if f["rule_id"] == "semgrep"]
        return ("PASS", "not run, as designed") if not ran and any("REPO_AUTOPSY_SEMGREP_CONFIG" in n for n in r["notes"]) else ("FAIL", f"findings={len(ran)} notes={r['notes']}")

    @check("semgrep: a registry pack is refused offline")
    def _():
        if not tools["semgrep"]:
            return "SKIP", "semgrep not installed"
        with Env(**{**base, "REPO_AUTOPSY_SEMGREP_CONFIG": "p/security-audit"}):
            r = security.scan(root, use_external=True)
        ran = [f for f in r["findings"] if f["rule_id"] == "semgrep"]
        return ("PASS", "refused, as designed") if not ran and any("offline" in n and "semgrep" in n for n in r["notes"]) else ("FAIL", f"findings={len(ran)} notes={r['notes']}")

    @check("semgrep: runs offline with a local rules file")
    def _():
        if not tools["semgrep"]:
            return "SKIP", "semgrep not installed"
        with Env(**{**base, "REPO_AUTOPSY_SEMGREP_CONFIG": str(root / "rules")}):
            r = security.scan(root, use_external=True)
        s = [f for f in r["findings"] if f["rule_id"] == "semgrep"]
        bad = [n for n in r["notes"] if "semgrep" in n and "not installed" not in n]
        return ("PASS", f"{len(s)} semgrep findings") if s and not bad else ("FAIL", f"findings={len(s)} notes={bad}")

    @check("gitleaks: real run on git history")
    def _():
        if not (tools["gitleaks"] and tools["git"]):
            return "SKIP", "needs gitleaks and git"
        with Env(**base):
            r = secrets_scan.scan(root, use_gitleaks=True)
        if r["history_findings"] is None or any("gitleaks" in n for n in r["notes"]):
            return "FAIL", f"history={r['history_findings']} notes={r['notes']}"
        return ("PASS", f"{len(r['history_findings'])} history findings") if r["history_findings"] else ("FAIL", "no history finding for the fake AWS key; check the gitleaks version and flags")

    @check("secrets: .env not covered by .gitignore is flagged")
    def _():
        r = secrets_scan.scan(root, use_gitleaks=False)
        return ("PASS", "flagged") if any(f["rule"] == "env-file-not-ignored" for f in r["findings"]) else ("FAIL", "not flagged")

    @check("deps: manifests read, extras kept")
    def _():
        with Env(**base):
            r = deps.scan(root)
        got = deps.inventory(root)
        names = {k[1] for k in got}
        return ("PASS", f"{sorted(names)}; checked={r['checked']}") if {"requests", "uvicorn"} <= names and not r["checked"] else ("FAIL", f"{names} checked={r['checked']}")

    @check("OSV: real lookup (use --online)")
    def _():
        if not args.online:
            return "SKIP", "run with --online to send package names to api.osv.dev"
        with Env(**{**base, "REPO_AUTOPSY_OFFLINE": None}):
            r = deps.scan(root, offline=False)
        return ("PASS", f"{r.get('vulnerable_total')} vulnerable packages") if r["checked"] and r.get("vulnerable_total") else ("FAIL", str(r["notes"]))

    @check("offline: no traffic leaves while REPO_AUTOPSY_OFFLINE=1")
    def _():
        lst = Listener()
        try:
            with Env(**{**base, "REPO_AUTOPSY_SEMGREP_CONFIG": "p/security-audit"}, **lst.env()):  # a registry pack is named, and must still be refused
                report.run(root, offline=None, use_external=True)
                security.scan(root, use_external=True)
                secrets_scan.scan(root, use_gitleaks=True)
            return ("PASS", "0 connection attempts (tools that ran: " + ", ".join(t for t in ("bandit", "semgrep", "gitleaks", "git") if tools[t]) + ")") if not lst.hits else ("FAIL", f"{len(lst.hits)} attempts: {lst.hits[:5]}")
        finally:
            lst.close()

    @check("semgrep network probe (use --probe-semgrep-network)")
    def _():
        if not args.probe_semgrep_network:
            return "SKIP", "optional"
        if not tools["semgrep"]:
            return "SKIP", "semgrep not installed"
        lst = Listener()
        try:
            with Env(**{**base, "REPO_AUTOPSY_OFFLINE": None, "REPO_AUTOPSY_SEMGREP_CONFIG": "p/security-audit"}, **lst.env()):
                security.scan(root, use_external=True)
            hosts = sorted({h.split()[1] if len(h.split()) > 1 else h for h in lst.hits})
            return "INFO", f"semgrep tried to reach: {hosts or 'nothing through the proxy (it may ignore proxy settings; use a firewall log instead)'}"
        finally:
            lst.close()

    @check("stdio MCP session with the real client")
    def _():
        from mcp.client import Client
        from mcp.client.stdio import StdioServerParameters
        env = {**os.environ, "PYTHONPATH": str(SRC), "REPO_AUTOPSY_OFFLINE": "1"}
        env.pop("REPO_AUTOPSY_ROOTS", None)
        params = StdioServerParameters(command=sys.executable, args=["-m", "repo_autopsy_mcp.server"], env=env)
        claims = json.dumps({"cited_paths": [".github/workflows/ci.yml", ".env", "app/missing.py"]})

        async def go():
            seen = {}
            async with Client(params) as c:
                seen["tools"] = sorted(t.name for t in (await c.list_tools()).tools)
                for tool, a in (("scan_complexity", {}), ("scan_cycles", {}), ("scan_security", {"use_external_tools": False}), ("scan_secrets", {"use_gitleaks": False}),
                                ("scan_dependencies", {}), ("quality_report", {"use_external_tools": False}), ("verify_architecture_claims", {"claims_json": claims}), ("verify_architecture_claims", {"cited_paths": [".env", "app/missing.py"]})):
                    r = await c.call_tool(tool, {"path": str(root), **a})
                    text = "".join(getattr(x, "text", "") for x in r.content)
                    key = tool if "cited_paths" not in a else "verify_plain_args"
                    seen[key] = ("ERR " if r.is_error else "ok ") + text[:200]
                    if tool == "verify_architecture_claims" and not r.is_error and "claims_json" in a:
                        seen["verify"] = json.loads(text)
                bad = await c.call_tool("scan_cycles", {"path": str(root / "nope")})
                seen["bad_path"] = "".join(getattr(x, "text", "") for x in bad.content)
            return seen

        s = asyncio.run(go())
        errs = {k: v for k, v in s.items() if k not in ("tools", "bad_path", "verify") and v.startswith("ERR")}
        missing_ok = s.get("verify", {}).get("missing_paths") == ["app/missing.py"]
        problems = []
        if "ok" not in s.get("verify_plain_args", "")[:3] or "app/missing.py" not in s.get("verify_plain_args", ""):
            problems.append(f"plain arguments: {s.get('verify_plain_args')}")
        if len(s["tools"]) != 7:
            problems.append(f"tools={s['tools']}")
        if errs:
            problems.append(f"errors={errs}")
        if "does not exist" not in s["bad_path"]:
            problems.append(f"bad path message: {s['bad_path']!r}")
        if not missing_ok:
            problems.append(f"dot paths: {s.get('verify', s['verify_architecture_claims'])}")
        server = "MCPServer (mcp 2.x)"
        return ("FAIL", "; ".join(problems)) if problems else ("PASS", f"7 tools, all calls ok, bad-path message names the cause; {server}")

    @check("Claude Code: is repo-autopsy registered?")
    def _():
        if not tools["claude"]:
            return "SKIP", "claude CLI not on PATH"
        p = subprocess.run(["claude", "mcp", "list"], capture_output=True, text=True, timeout=120)
        out = (p.stdout + p.stderr).strip()
        hint = "claude mcp add repo-autopsy -- " + (shutil.which("repo-autopsy-mcp") or "repo-autopsy-mcp")
        return ("PASS", "listed") if "repo-autopsy" in out else ("INFO", f"not registered. To add it: {hint}")

    shutil.rmtree(tmp, ignore_errors=True)
    out = Path(args.out).resolve()
    out.write_text(json.dumps({"info": info, "results": RESULTS}, indent=1), encoding="utf-8")
    n = {s: sum(r["status"] == s for r in RESULTS) for s in ("PASS", "FAIL", "SKIP", "INFO")}
    print(f"\n{n['PASS']} passed, {n['FAIL']} failed, {n['SKIP']} skipped, {n['INFO']} info. Results written to {out}")
    sys.exit(1 if n["FAIL"] else 0)


if __name__ == "__main__":
    main()
