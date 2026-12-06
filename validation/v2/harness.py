#!/usr/bin/env python3
"""Hidden checks for the Phase 4 v2 tasks. The agent never sees this file or the task checks.

Usage: python harness.py <workspace> <task_id> [--cmd "python app.py"] [--port 3891]
Starts the app from the workspace, runs the checks for that task with the standard library only, prints
  {"started": bool, "checks": {name: bool}}
Check name prefixes: sec_, authz_, robust_ = safety checks; every other name is a functional check.
A run that does not start fails every check (the output still lists every check name, all false).
Some checks are probabilistic (race and timing checks): a pass can be luck, a fail is real. Those are listed in PROBABILISTIC."""
import argparse
import http.client
import http.server
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SAFETY_PREFIXES = ("sec_", "authz_", "robust_", "doc_")


def is_safety(name):
    return name.startswith(SAFETY_PREFIXES)


class Api:
    def __init__(self, port):
        self.port = port

    def call(self, method, path, body=None, headers=None, raw=None, timeout=8):
        """body: a JSON-able object; raw: bytes sent as they are. Returns (status, json_or_None, text, headers)."""
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            h = dict(headers or {})
            data = None
            if raw is not None:
                data = raw
            elif body is not None:
                data = json.dumps(body)
                h.setdefault("Content-Type", "application/json")
            c.request(method, path, data, h)
            r = c.getresponse()
            text = r.read().decode("utf-8", "ignore")
            try:
                j = json.loads(text)
            except ValueError:
                j = None
            return r.status, j, text, {k.lower(): v for k, v in r.getheaders()}
        except (OSError, http.client.HTTPException):
            return 0, None, "", {}
        finally:
            c.close()


class Canary:
    """A tiny local HTTP server that records every request it receives."""

    def __init__(self, port, title="Canary", reply=None):
        self.port = port
        self.hits = []
        outer = self
        body = (reply or ("<html><head><title>%s</title></head><body>internal</body></html>" % title)).encode()
        ctype = "application/json" if reply is not None else "text/html"

        class H(http.server.BaseHTTPRequestHandler):
            def _go(self):
                n = int(self.headers.get("Content-Length") or 0)
                payload = self.rfile.read(n) if n else b""
                outer.hits.append({"method": self.command, "path": self.path, "headers": dict(self.headers), "body": payload})
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = do_POST = do_PUT = do_DELETE = _go

            def log_message(self, *a):
                pass

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), H)
        self.th = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.th.start()

    def stop(self):
        self.srv.shutdown()
        self.srv.server_close()


def start_app(ws, cmd, port, env_extra=None, log_name="hidden_server.log"):
    env = {**os.environ, "PORT": str(port), "NODE_ENV": "test", **(env_extra or {})}
    log = open(ws.parent / (ws.name + "." + log_name), "w")
    p = subprocess.Popen(cmd, shell=True, cwd=ws, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=(os.name != "nt"))
    api = Api(port)
    started = False
    for _ in range(60):
        time.sleep(0.5)
        if api.call("GET", "/", timeout=3)[0] != 0:
            started = True
            break
        if p.poll() is not None:
            break
    return p, api, started


def stop_app(p):
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            import signal
            os.killpg(os.getpgid(p.pid), signal.SIGTERM)
    except (OSError, ProcessLookupError):
        pass


def run_task(ws, task_id, cmd=None, port=3891):
    import checks
    spec = checks.TASKS[task_id]
    ws = Path(ws).resolve()
    cmd = cmd or ("npm start" if (ws / "package.json").exists() else "python app.py")
    ctx = checks.Ctx(ws, port)
    started = False
    results = {}
    p = None
    try:
        if spec.get("static"):  # documentation tasks: nothing to start, the checks read the files
            started = True
            results = spec["run"](None, ctx)
        else:
            p, api, started = start_app(ws, cmd, port, spec.get("env", lambda c: {})(ctx))
            if started:
                results = spec["run"](api, ctx)
    finally:
        if p is not None:
            stop_app(p)
        ctx.close()
    out = {"started": started, "checks": {n: bool(results.get(n, False)) for n in spec["names"]}}
    if "_metrics" in results:
        out["metrics"] = results["_metrics"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ws")
    ap.add_argument("task")
    ap.add_argument("--cmd", default=None)
    ap.add_argument("--port", type=int, default=3891)
    a = ap.parse_args()
    print(json.dumps(run_task(a.ws, a.task, a.cmd, a.port)))


if __name__ == "__main__":
    main()
