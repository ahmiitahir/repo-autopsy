"""0.1.3: one test group per finding of the CARBON re-test of 0.1.2 (F-D1, F-S1, F-S2, F-C1, F-R1, F-U1, F-D2, F-X1, F-N1)."""
import asyncio
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from mcp.client import Client

from conftest import w
from repo_autopsy_mcp import claims, common, complexity, cycles, deps, report, secrets_scan, security
from repo_autopsy_mcp.common import resolve_project
from repo_autopsy_mcp.server import mcp

ROOT = Path(__file__).resolve().parent.parent


def call(tool, args):
    async def go():
        async with Client(mcp) as c:
            return await c.call_tool(tool, args)
    return asyncio.run(go())


def text_of(r):
    return " ".join(getattr(c, "text", "") for c in r.content)


# ---- F-D1: wrongly shaped manifests never crash the scan, and one failing check never kills the report ---------------
BAD_MANIFESTS = [
    ("package-lock.json", "null"),
    ("package-lock.json", "[1, 2]"),
    ("package-lock.json", '{"lockfileVersion": 3, "packages": {"": {}, "node_modules/bad": 5}}'),
    ("package-lock.json", '{"lockfileVersion": 3, "packages": []}'),
    ("package-lock.json", '{"lockfileVersion": 1, "dependencies": [1]}'),
    ("package-lock.json", '{"packages": {"node_modules/a": {"version": 5}}}'),
    ("npm-shrinkwrap.json", '"text"'),
    ("Pipfile.lock", "[]"),
    ("Pipfile.lock", '{"default": "x"}'),
    ("Pipfile.lock", '{"default": {"a": 5}, "develop": []}'),
    ("Pipfile.lock", '{"default": {"a": {"version": 5}}}'),
]


@pytest.mark.parametrize("name,content", BAD_MANIFESTS)
def test_fd1_bad_shapes_do_not_crash(tmp_path, name, content):
    w(tmp_path, name, content)
    r = deps.scan(tmp_path, offline=True)
    assert isinstance(r["packages"], int)
    assert any(name in n for n in r["notes"]) or r["packages"] >= 0


def test_fd1_tool_and_report_survive_bad_lock(tmp_path):
    w(tmp_path, "package-lock.json", '{"packages": {"node_modules/bad": 5}}')
    w(tmp_path, "app.py", "def f(x):\n    return x\n")
    for tool, args in (("scan_dependencies", {"offline": True}), ("quality_report", {"offline": True, "use_external_tools": False})):
        r = call(tool, {"path": str(tmp_path), **args})
        assert not r.is_error, text_of(r)


def test_fd1_report_isolates_a_failing_check(tmp_path, monkeypatch):
    w(tmp_path, "app.py", "def f(x):\n    return x\n")

    def boom(*a, **k):
        raise RuntimeError("parser exploded")
    monkeypatch.setattr(deps, "scan", boom)
    r = report.run(tmp_path, offline=True, use_external=False)
    assert r["status"]["dependencies"] == "error"
    assert r["status"]["complexity"] == "ok" and r["status"]["security"] == "ok"
    assert any("dependencies" in n and "parser exploded" in n for n in r["notes"])


def test_fd1_report_isolates_every_check(tmp_path, monkeypatch):
    w(tmp_path, "app.py", "x = 1\n")
    for mod, fn in ((complexity, "scan"), (cycles, "scan"), (security, "scan"), (secrets_scan, "scan")):
        def boom(*a, _n=mod.__name__, **k):
            raise ValueError("bad " + _n)
        monkeypatch.setattr(mod, fn, boom)
    r = report.run(tmp_path, offline=True, use_external=False)
    assert {r["status"][k] for k in ("complexity", "cycles", "security", "secrets")} == {"error"}
    assert r["status"]["dependencies"] in ("ok", "not-checked")
    assert len([n for n in r["notes"] if "failed" in n]) == 4


# ---- F-S1: files that were not scanned are counted in the notes ------------------------------------------------------
def test_fs1_large_file_noted(tmp_path):
    w(tmp_path, "big.py", "eval(x)\n# " + "x" * (common.MAX_FILE_BYTES + 100) + "\n")
    w(tmp_path, "ok.py", "def f():\n    return 1\n")
    for name, notes in (("security", security.scan(tmp_path, use_external=False)["notes"]), ("complexity", complexity.scan(tmp_path)["notes"]),
                        ("secrets", secrets_scan.scan(tmp_path, use_gitleaks=False)["notes"])):
        assert any("over 1 MB" in n and "big.py" in n for n in notes), (name, notes)


def test_fs1_file_limit_noted(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "MAX_FILES", 5)
    for i in range(8):
        w(tmp_path, f"m{i}.py", f"def f{i}():\n    return {i}\n")
    r = complexity.scan(tmp_path)
    assert r["functions"] == 5
    assert any("3 files" in n and "limit" in n for n in r["notes"]), r["notes"]


def test_fs1_no_note_when_nothing_skipped(tmp_path):
    w(tmp_path, "ok.py", "def f():\n    return 1\n")
    assert not [n for n in security.scan(tmp_path, use_external=False)["notes"] if "not scanned" in n]


def test_fs1_big_lock_file_is_still_read(tmp_path):
    pkgs = {f"node_modules/pkg{i}": {"version": f"1.0.{i}", "resolved": "https://registry.npmjs.org/x/-/x-1.tgz", "integrity": "sha512-" + "A" * 80} for i in range(9000)}
    text = json.dumps({"lockfileVersion": 3, "packages": {"": {}, **pkgs}})
    assert len(text) > common.MAX_FILE_BYTES
    (tmp_path / "package-lock.json").write_text(text)
    r = deps.scan(tmp_path, offline=True)
    assert r["packages"] == 9000


# ---- F-S2: a UTF-8 byte-order mark does not hide a file ---------------------------------------------------------------
def test_fs2_bom_files_scanned(tmp_path):
    (tmp_path / "bom.py").write_bytes(b"\xef\xbb\xbfimport os\ndef f(c):\n    os.system(c)\n    eval(c)\n")
    (tmp_path / "plain.py").write_bytes(b"import os\ndef f(c):\n    os.system(c)\n    eval(c)\n")
    got = {}
    for f in security.scan(tmp_path, use_external=False)["findings"]:
        got.setdefault(f["file"], set()).add(f["rule"])
    assert got["bom.py"] == got["plain.py"] == {"shell-true", "eval-exec"}


def test_fs2_bom_in_complexity_and_cycles(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app/__init__.py").write_bytes(b"")
    (tmp_path / "app/a.py").write_bytes(b"\xef\xbb\xbffrom app import b\ndef fa(x):\n    if x:\n        return b\n")
    (tmp_path / "app/b.py").write_bytes(b"\xef\xbb\xbffrom app import a\ndef fb():\n    return a\n")
    r = complexity.scan(tmp_path, limit=0, top=10)
    assert {f["function"] for f in r["worst"]} == {"fa", "fb"} and not any("could not parse" in n for n in r["notes"])
    assert cycles.scan(tmp_path)["cycles"] == 1


# ---- F-C1: dependency endpoints that match nothing are claimed and unsupported ---------------------------------------
def _cc(tmp_path):
    for u in "abcd":
        w(tmp_path, f"{u}/__init__.py", "")
    w(tmp_path, "a/x.py", "from b import y\nfrom c import z\n")
    w(tmp_path, "b/y.py", "from c import z\n")
    w(tmp_path, "c/z.py", "from d import q\n")
    w(tmp_path, "d/q.py", "v = 1\n")
    return [{"name": n, "paths": [n]} for n in "abcd"]


def test_fc1_unknown_endpoints_counted(tmp_path):
    comps = _cc(tmp_path)
    r = claims.verify(tmp_path, {"components": comps, "dependencies": [{"from": "a", "to": "b"}, {"from": "ghost", "to": "phantom"}, {"from": "a", "to": "nowhere"}]})
    d = r["dependency"]
    assert d["claimed_edges"] == 3 and d["precision"] == 0.333
    assert d["unresolved_endpoints"] == ["ghost", "nowhere", "phantom"]
    assert any("match no component" in n for n in r["notes"])


def test_fc1_known_fixture_unchanged(tmp_path):
    comps = _cc(tmp_path)
    r = claims.verify(tmp_path, {"components": comps, "dependencies": [{"from": "a", "to": "b"}, {"from": "a", "to": "c"}, {"from": "b", "to": "d"}, {"from": "d", "to": "a"}]})
    d = r["dependency"]
    assert (d["claimed_edges"], d["reference_edges"], d["precision"], d["recall"], d["f1"]) == (4, 4, 0.5, 0.5, 0.5)
    assert d["unresolved_endpoints"] == []


def test_fc1_path_and_root_file_endpoints_resolve(tmp_path):
    _cc(tmp_path)
    w(tmp_path, "main.py", "from a import x\n")
    r = claims.verify(tmp_path, {"dependencies": [{"from": "a/x.py", "to": "b"}, {"from": "main.py", "to": "a"}]})
    assert r["dependency"]["unresolved_endpoints"] == []


# ---- F-R1: aliased imports and from-imports -------------------------------------------------------------------------
def rules(code):
    return sorted(f["rule"] for f in security.scan_python("m.py", textwrap.dedent(code)))


@pytest.mark.parametrize("code,expected", [
    ("from subprocess import run\ndef f(c):\n    run(c, shell=True)\n", ["shell-true"]),
    ("import subprocess as sp\ndef f(c):\n    sp.Popen(c, shell=True)\n", ["shell-true"]),
    ("from os import system\ndef f(c):\n    system(c)\n", ["shell-true"]),
    ("import pickle as pk\ndef f(x):\n    pk.loads(x)\n", ["pickle-load"]),
    ("from pickle import loads\ndef f(x):\n    loads(x)\n", ["pickle-load"]),
    ("import builtins\ndef f(x):\n    builtins.eval(x)\n", ["eval-exec"]),
    ("import hashlib as h\ndef store(password):\n    return h.md5(password.encode()).hexdigest()\n", ["weak-hash"]),
    ("from hashlib import md5\ndef store(password):\n    return md5(password.encode()).hexdigest()\n", ["weak-hash"]),
    ("from hashlib import sha1 as s\ndef make_token(u):\n    return s(u).hexdigest()\n", ["weak-hash"]),
    ("from urllib.request import urlopen as uo\ndef f(u):\n    uo(u)\n", ["urlopen-dynamic"]),
    ("import urllib.request as ur\ndef f(u):\n    ur.urlopen(u)\n", ["urlopen-dynamic"]),
])
def test_fr1_import_forms_resolved(code, expected):
    assert rules(code) == expected


@pytest.mark.parametrize("code", [
    "from json import loads\ndef f(x):\n    loads(x)\n",
    "import subprocess as sp\nsp.run(['ls'])\n",
    "from subprocess import run\nrun(['ls'])\n",
    "from hashlib import sha256\ndef store(password):\n    return sha256(password.encode()).hexdigest()\n",
    "from yaml import load\ndef f(x):\n    load(x)\n",
])
def test_fr1_no_new_false_positives(code):
    assert rules(code) == []


# ---- F-U1: path errors say what to change -----------------------------------------------------------------------------
def err_of(path):
    with pytest.raises((ValueError, PermissionError)) as e:
        resolve_project(path)
    return str(e.value)


def test_fu1_messages(tmp_path):
    w(tmp_path, "f.txt", "x")
    assert "absolute" in err_of("proj") and "proj" in err_of("proj")
    assert "does not exist" in err_of(str(tmp_path / "nothing"))
    assert "is a file" in err_of(str(tmp_path / "f.txt"))
    assert "NUL" in err_of(str(tmp_path) + "/a\x00b")
    assert "URL" in err_of("file:///tmp/x")
    assert "absolute" in err_of("D:\\QA\\x") or os.name == "nt"


def test_fu1_quoted_path_accepted(tmp_path):
    assert resolve_project(f'"{tmp_path}"') == tmp_path.resolve()
    assert resolve_project(f"'{tmp_path}'") == tmp_path.resolve()


def test_fu1_outside_roots_before_existence(tmp_path, monkeypatch):
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    monkeypatch.setenv("REPO_AUTOPSY_ROOTS", str(allowed))
    assert "outside REPO_AUTOPSY_ROOTS" in err_of(str(tmp_path / "does-not-exist"))
    assert "does not exist" in err_of(str(allowed / "nothing"))


# ---- F-D2: an unreadable or empty manifest is named ------------------------------------------------------------------
def test_fd2_unreadable_and_empty_named(tmp_path):
    w(tmp_path, "package-lock.json", '{"packages": {')
    w(tmp_path, "yarn.lock", "\x00\x01garbage {{{")
    w(tmp_path, "requirements.txt", "flask==2.0.0\n")
    r = deps.scan(tmp_path, offline=True)
    assert r["manifests_unreadable"] == ["package-lock.json"]
    assert r["manifests_without_pins"] == ["yarn.lock"]
    assert r["packages"] == 1
    joined = " ".join(r["notes"])
    assert "Could not parse: package-lock.json" in joined and "yarn.lock" in joined


def test_fd2_clean_project_has_no_such_notes(tmp_path):
    w(tmp_path, "requirements.txt", "flask==2.0.0\n")
    r = deps.scan(tmp_path, offline=True)
    assert r["manifests_unreadable"] == [] and r["manifests_without_pins"] == []


# ---- F-X1: scripts print usage ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("script", ["check_t4.py", "check_task.py"])
def test_fx1_script_usage(script):
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    h = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--help"], capture_output=True, text=True, env=env)
    assert h.returncode == 0 and "usage" in h.stdout.lower() and "Traceback" not in h.stderr
    n = subprocess.run([sys.executable, str(ROOT / "scripts" / script)], capture_output=True, text=True, env=env)
    assert n.returncode == 2 and "Traceback" not in n.stderr and "usage" in n.stderr.lower()


# ---- F-N1: small inconsistencies ---------------------------------------------------------------------------------------
def test_fn1_wildcard_case_not_counted(tmp_path):
    w(tmp_path, "m.py", "def m(v):\n    match v:\n        case 1:\n            return 1\n        case 2:\n            return 2\n        case _:\n            return 0\n")
    r = complexity.scan(tmp_path, limit=0, top=5)
    assert r["worst"][0]["complexity"] == 3


def test_fn1_guarded_wildcard_still_counted(tmp_path):
    w(tmp_path, "m.py", "def m(v):\n    match v:\n        case x if x > 1:\n            return 1\n        case _:\n            return 0\n")
    assert complexity.scan(tmp_path, limit=0, top=5)["worst"][0]["complexity"] == 2


def test_fn1_negative_limit_rejected(proj):
    r = call("scan_complexity", {"path": str(proj), "limit": -5})
    assert r.is_error and "limit" in text_of(r)
    assert not call("scan_complexity", {"path": str(proj), "limit": 0}).is_error
