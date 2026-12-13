"""Checks the comparator plumbing without network, and without any scanner installed.

Run:  python3 test_comparator.py
Plain asserts, no pytest, so it works on a bare checkout.
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "mcp-server" / "src"))
import scanners                                     # noqa: E402
from run_recall import score                        # noqa: E402

ok = 0


def check(name, cond):
    global ok
    assert cond, "FAIL: " + name
    ok += 1


# --- path normalisation ---------------------------------------------------------------------
root = "/tmp/repo"
check("strips ./", scanners._rel("./app/views.py", root) == "app/views.py")
check("plain stays", scanners._rel("app/views.py", root) == "app/views.py")
check("backslashes", scanners._rel("app\\views.py", root) == "app/views.py")
check("absolute under root", scanners._rel("/tmp/repo/app/views.py", root) == "app/views.py")
check("absolute outside root keeps tail", "/" not in scanners._rel("/other/x.py", root)[:1])

# --- CWE metadata, every shape these tools emit -----------------------------------------------
check("semgrep list", scanners._cwes(["CWE-89: Improper Neutralization of Special Elements"]) == {89})
check("semgrep multi", scanners._cwes(["CWE-94: Code Injection", "CWE-95: Eval Injection"]) == {94, 95})
check("bare string", scanners._cwes("CWE-22") == {22})
check("space form", scanners._cwes("CWE 918 Server-Side Request Forgery") == {918})
check("bandit dict", scanners._cwes({"id": 89, "link": "https://cwe.mitre.org/..."}) == {89})
check("bandit int", scanners._cwes(502) == {502})
check("none", scanners._cwes(None) == set())
check("no cwe in text", scanners._cwes(["audit rule, no class"]) == set())

# --- semgrep adapter against a stub executable --------------------------------------------------
BLOB = {"results": [
    {"path": "./app/fetch.py", "start": {"line": 42}, "end": {"line": 42},
     "check_id": "python.requests.security.ssrf",
     "extra": {"metadata": {"cwe": ["CWE-918: Server-Side Request Forgery (SSRF)"]}}},
    {"path": "app/util.py", "start": {"line": 7},
     "check_id": "python.lang.security.audit.eval-detected",
     "extra": {"metadata": {"cwe": ["CWE-95: Eval Injection"]}}},
    {"path": "app/style.py", "start": {"line": 3}, "check_id": "generic.style.thing",
     "extra": {"metadata": {}}},
], "errors": []}

with tempfile.TemporaryDirectory() as td:
    binp = Path(td) / "bin"
    binp.mkdir()
    stub = binp / "semgrep"
    stub.write_text('#!/bin/sh\nif [ "$1" = "--version" ]; then echo "1.95.0"; exit 0; fi\ncat <<\'J\'\n'
                    + json.dumps(BLOB) + "\nJ\n")
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    env_path = os.environ["PATH"]
    os.environ["PATH"] = str(binp) + os.pathsep + env_path
    try:
        repo = Path(td) / "repo"
        repo.mkdir()
        findings, meta = scanners.run_semgrep(repo, class_rules={}, timeout=60)
    finally:
        os.environ["PATH"] = env_path

check("semgrep parsed 3", len(findings) == 3)
check("semgrep path normalised", findings[0]["file"] == "app/fetch.py")
check("semgrep line", findings[0]["line"] == 42)
check("semgrep cwe", findings[0]["cwes"] == {918})
check("semgrep ruleless cwe empty", findings[2]["cwes"] == set())
check("semgrep version captured", "1.95.0" in meta["version"])
check("semgrep command recorded", "--metrics=off" in meta["command"])

# --- scoring: a comparator finding counts via its own declared CWE -------------------------------
changed = {"app/fetch.py": {40, 41, 42}}
r = score(findings, changed, 918)
check("comparator class hit", r["class_line_hit_w10"] is True)
check("comparator any hit", r["any_line_hit_w10"] is True)
check("comparator best recorded", "ssrf" in r["best"])
check("in-scope count excludes other files", r["in_scope_findings"] == 1)

# a finding of the wrong class on the right line is an any-hit, never a class-hit
r2 = score([{"file": "app/fetch.py", "line": 41, "rule": "generic.style.thing", "cwes": set()}],
           changed, 918)
check("wrong class not a class hit", r2["class_line_hit_w10"] is False)
check("wrong class still any hit", r2["any_line_hit_w10"] is True)

# --- scoring: our own findings, with no cwes key, behave exactly as in the first run -------------
legacy = [{"file": "app/fetch.py", "line": 42, "rule": "ssrf-dynamic-url"}]
r3 = score(legacy, changed, 918)
check("legacy class hit unchanged", r3["class_line_hit_w10"] is True)
legacy_wrong = [{"file": "app/fetch.py", "line": 42, "rule": "weak-hash"}]
r4 = score(legacy_wrong, changed, 918)
check("legacy wrong rule still not a class hit", r4["class_line_hit_w10"] is False)
check("legacy wrong rule is an any hit", r4["any_line_hit_w10"] is True)

# --- window behaviour is unchanged ---------------------------------------------------------------
far = [{"file": "app/fetch.py", "line": 60, "rule": "ssrf-dynamic-url"}]
r5 = score(far, changed, 918)
check("18 lines away misses w10", r5["class_line_hit_w10"] is False)
check("18 lines away catches w25", r5["class_line_hit_w25"] is True)

# --- the runner imports and its CLI validates ------------------------------------------------------
p = subprocess.run([sys.executable, str(HERE / "run_comparator.py"), "--scanners", "nope"],
                   capture_output=True, text=True, timeout=120)
check("unknown scanner rejected", p.returncode != 0 and "unknown scanner" in (p.stdout + p.stderr))
p = subprocess.run([sys.executable, str(HERE / "run_comparator.py"), "--help"],
                   capture_output=True, text=True, timeout=120)
check("runner --help works", p.returncode == 0 and "--scanners" in p.stdout)

print("%d checks passed" % ok)
