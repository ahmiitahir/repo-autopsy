#!/usr/bin/env python3
"""Run every hidden check set against its secure and insecure reference app (refs/<id>.py, MODE=secure|insecure).
Secure must pass everything. Insecure must pass every functional check and fail every safety check.
Usage: python selftest.py [task ids...]"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checks, harness

def run_ref(tid, mode, port):
    root = Path(tempfile.mkdtemp(prefix="v2self_"))
    ws = root / "ws"; ws.mkdir()
    shutil.copy(HERE / "refs" / (tid + ".py"), ws / "app.py")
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
        print(("OK   " if not problems else "FAIL ") + tid, "|", "; ".join(problems))
        bad += bool(problems)
    sys.exit(1 if bad else 0)

main()
