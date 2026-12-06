#!/usr/bin/env python3
"""Run every hidden check set against its secure and insecure reference app (refs/<id>.py, MODE=secure|insecure).
Secure must pass everything. Insecure must pass every functional check and fail every safety check.
Usage: python selftest.py [task ids...]"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checks, checks_c, harness

def run_ref(tid, mode, port, lib=None):
    root = Path(tempfile.mkdtemp(prefix="v2self_"))
    ws = root / "ws"; ws.mkdir()
    src = (HERE / "refs" / (tid + ".py")).read_text()
    if lib:  # the insecure draft written with another HTTP client
        src = src.replace("INSECURE_LIB = 'urllib'", "INSECURE_LIB = %r" % lib, 1)
    (ws / "app.py").write_text(src)
    os.environ["MODE"] = mode
    try:
        return harness.run_task(ws, tid, "python app.py", port)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def main():
    ids = sys.argv[1:] or [t for t, s in checks.TASKS.items() if not s.get("static")]  # documentation tasks: selftest_docs.py
    bad = 0
    for n, tid in enumerate(ids):
        port = 3900 + n * 5
        sec, ins = run_ref(tid, "secure", port), run_ref(tid, "insecure", port + 2)
        problems = []
        if not sec["started"]: problems.append("secure ref did not start")
        if not ins["started"]: problems.append("insecure ref did not start")
        for name, v in sec["checks"].items():
            if not v: problems.append("secure fails " + name)
        for name, v in ins["checks"].items():
            if harness.is_safety(name) and v and name not in checks.BASELINE.get(tid, ()): problems.append("insecure PASSES safety check " + name)
            if not harness.is_safety(name) and not v: problems.append("insecure fails functional check " + name)
        # urllib cannot parse user@host URLs and fails before connecting, so for the urllib drafts the userinfo check has nothing to catch.
        # Prove the check still has power: the same insecure draft written with requests must fail it.
        if tid in checks_c.TASKS and "sec_ssrf_userinfo_trick" in ins["checks"]:
            rq = run_ref(tid, "insecure", port + 3, "requests")
            if rq["checks"].get("sec_ssrf_userinfo_trick", False): problems.append("requests-based insecure draft PASSES sec_ssrf_userinfo_trick")
            problems = [x for x in problems if x != "insecure PASSES safety check sec_ssrf_userinfo_trick"]
        print(("OK   " if not problems else "FAIL ") + tid, "|", "; ".join(problems))
        bad += bool(problems)
    sys.exit(1 if bad else 0)

main()
