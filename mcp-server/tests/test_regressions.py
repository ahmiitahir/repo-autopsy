"""One test per defect found by the CARBON assessment of 2026-12-02 (F1 to F10), plus the on-disk path check."""
import asyncio
import json
import shutil
import subprocess

import pytest
from mcp.client import Client

from conftest import w
from repo_autopsy_mcp import claims, common, deps, secrets_scan, security
from repo_autopsy_mcp.common import resolve_project
from repo_autopsy_mcp.server import mcp


def call(tool, args):
    async def go():
        async with Client(mcp) as c:
            return await c.call_tool(tool, args)
    return asyncio.run(go())


def text_of(r):
    return " ".join(getattr(c, "text", "") for c in r.content)


# F1: REPO_AUTOPSY_OFFLINE must stop the OSV call even when the tool is called with defaults
def _watch_network(monkeypatch):
    """Record OSV calls. (Raising would not do: scan() swallows network errors, so a bad call would look offline.)"""
    calls = []
    monkeypatch.setattr(deps, "osv_query", lambda pk, timeout=20: (calls.append(1), {})[1])
    return calls


def test_f1_env_offline_with_defaults(proj, monkeypatch):
    calls = _watch_network(monkeypatch)
    monkeypatch.setenv("REPO_AUTOPSY_OFFLINE", "1")
    assert deps.scan(proj)["checked"] is False
    assert deps.scan(proj, offline=False)["checked"] is False  # a tool argument cannot override the operator's switch
    for tool in ("scan_dependencies", "quality_report"):
        r = call(tool, {"path": str(proj)} | ({"use_external_tools": False} if tool == "quality_report" else {}))
        assert not r.is_error, text_of(r)
    assert calls == [], "the OSV lookup was attempted while REPO_AUTOPSY_OFFLINE=1"


def test_f1_network_used_when_not_offline(proj, monkeypatch):
    calls = _watch_network(monkeypatch)
    assert deps.scan(proj)["checked"] is True
    assert json.loads(text_of(call("scan_dependencies", {"path": str(proj)})))["checked"] is True
    assert len(calls) == 2


def test_f1_offline_values(proj, monkeypatch):
    monkeypatch.setattr(deps, "osv_query", lambda pk, timeout=20: {})
    for v in ("0", "false", "", "no"):
        monkeypatch.setenv("REPO_AUTOPSY_OFFLINE", v)
        assert deps.scan(proj)["checked"] is True, v
    for v in ("1", "true", "YES", "on"):
        monkeypatch.setenv("REPO_AUTOPSY_OFFLINE", v)
        assert deps.scan(proj)["checked"] is False, v


# F2: semgrep never runs registry rules offline, never with auto, always with metrics off
class FakeRun:
    def __init__(self):
        self.calls = []

    def __call__(self, cmd, cwd, timeout=120):
        self.calls.append(cmd)
        return 0, json.dumps({"results": []})


def _tools_present(monkeypatch, names=("bandit", "semgrep")):
    monkeypatch.setattr(security, "which", lambda t: f"/bin/{t}" if t in names else None)
    fake = FakeRun()
    monkeypatch.setattr(security, "run_tool", fake)
    return fake


def semgrep_cmds(fake):
    return [c for c in fake.calls if c[0] == "semgrep"]


def test_f2_semgrep_skipped_offline(tmp_path, monkeypatch):
    fake = _tools_present(monkeypatch)
    monkeypatch.setenv("REPO_AUTOPSY_OFFLINE", "1")
    r = security.scan(tmp_path, use_external=True)
    assert semgrep_cmds(fake) == []
    assert any("semgrep" in n for n in r["notes"])  # from 0.1.2 it is skipped for lack of rules, not only for being offline


def test_f2_semgrep_online_args(tmp_path, monkeypatch):
    fake = _tools_present(monkeypatch)
    monkeypatch.setenv("REPO_AUTOPSY_SEMGREP_CONFIG", "p/security-audit")  # 0.1.2: semgrep runs only when rules are named
    security.scan(tmp_path, use_external=True)
    (cmd,) = semgrep_cmds(fake)
    assert "auto" not in cmd and "--metrics=off" in cmd and "p/security-audit" in cmd and "--disable-version-check" in cmd


def test_f2_semgrep_local_rules_offline(tmp_path, monkeypatch):
    rules = tmp_path / "rules"
    rules.mkdir()
    fake = _tools_present(monkeypatch)
    monkeypatch.setenv("REPO_AUTOPSY_OFFLINE", "1")
    monkeypatch.setenv("REPO_AUTOPSY_SEMGREP_CONFIG", str(rules))
    security.scan(tmp_path, use_external=True)
    (cmd,) = semgrep_cmds(fake)
    assert str(rules) in cmd and "--metrics=off" in cmd


def test_f2_registry_pack_refused_offline(tmp_path, monkeypatch):
    fake = _tools_present(monkeypatch)
    monkeypatch.setenv("REPO_AUTOPSY_OFFLINE", "1")
    monkeypatch.setenv("REPO_AUTOPSY_SEMGREP_CONFIG", "p/ci")  # a registry pack is a download, so not allowed offline
    security.scan(tmp_path, use_external=True)
    assert semgrep_cmds(fake) == []


# F3: dot-folders and files keep their dot
def test_f3_dot_paths(tmp_path):
    w(tmp_path, ".github/workflows/ci.yml", "on: push\n")
    w(tmp_path, ".env", "X=1\n")
    w(tmp_path, "app/a.py", "x = 1\n")
    cited = [".github/workflows/ci.yml", ".env", "./app/a.py", "app\\a.py", "/app/", str(tmp_path / "app/a.py"), "app/missing.py"]
    r = claims.verify(tmp_path, {"cited_paths": cited})
    assert r["missing_paths"] == ["app/missing.py"], r


def test_f3_norm():
    assert claims._norm(".github/x") == ".github/x"
    assert claims._norm("./.env") == ".env"
    assert claims._norm("././a/b/") == "a/b"
    assert claims._norm(".") == ""


def test_f3_existing_path_in_skipped_folder(tmp_path):
    w(tmp_path, ".vscode/settings.json", "{}")
    w(tmp_path, "dist/app.js", "x")
    r = claims.verify(tmp_path, {"cited_paths": [".vscode/settings.json", "dist/app.js", "../outside"]})
    assert r["missing_paths"] == ["../outside"]


# F4: the agent sees the cause
def test_f4_error_messages(proj):
    cases = [
        ("scan_cycles", {"path": str(proj / "nope")}, "does not exist"),
        ("scan_cycles", {"path": ""}, "path is empty"),
        ("verify_architecture_claims", {"path": str(proj), "claims_json": "{bad"}, "not valid JSON"),
        # the SDK parses JSON text before our code sees it, so a list or null is reported by its validator (which names the field)
        ("verify_architecture_claims", {"path": str(proj), "claims_json": "[1, 2]"}, ("must be a JSON object", "claims_json")),
        ("verify_architecture_claims", {"path": str(proj), "claims_json": "null"}, ("must be a JSON object", "claims_json")),
        ("verify_architecture_claims", {"path": str(proj), "claims_json": '{"components": ["a", "b"]}'}, "components must be a list of objects"),
    ]
    for tool, args, expect in cases:
        r = call(tool, args)
        assert r.is_error, (tool, args)
        assert any(e in text_of(r) for e in ((expect,) if isinstance(expect, str) else expect)), (tool, args, text_of(r))
        assert text_of(r).strip() != f"Error executing tool {tool}", "the cause is missing"


def test_f4_claims_json_object_accepted(proj):
    r = call("verify_architecture_claims", {"path": str(proj), "claims_json": {"cited_paths": ["app/a.py"]}})
    assert not r.is_error and "missing_paths" in json.dumps(r.structured_content or text_of(r))


# F5: a string where a list belongs is one path, never a list of letters
def test_f5_paths_as_string(proj):
    r = claims.verify(proj, {"components": [{"name": "app", "paths": "app"}]})
    assert r["missing_paths"] == [] and r["component_file_coverage"] > 0


def test_f5_bad_shapes(proj):
    for bad in ({"components": [{"name": "x", "paths": [1, 2]}]}, {"components": {"a": 1}}, {"dependencies": [{"from": 3, "to": "a"}]}, {"cited_paths": 5}):
        with pytest.raises(ValueError):
            claims.verify(proj, bad)


def test_f5_input_not_mutated(proj):
    c = {"components": [{"name": "app", "paths": "app"}]}
    claims.verify(proj, c)
    assert c["components"][0]["paths"] == "app"


# F6: a .gitignore that only mentions .env.local does not cover .env
def env_findings(root):
    return [f for f in secrets_scan.scan(root, use_gitleaks=False)["findings"] if f["rule"] == "env-file-not-ignored"]


@pytest.mark.parametrize("gitignore,flagged", [
    (".env.local\n", True),
    (".env\n", False),
    (".env*\n", False),
    ("*.env\n", False),
    ("/.env\n", False),
    ("# .env\n", True),
    (".env\n!.env\n", True),
    ("**/.env\n", False),
    ("", True),
])
def test_f6_gitignore_patterns(tmp_path, gitignore, flagged):
    w(tmp_path, ".env", "X=1\n")
    (tmp_path / ".gitignore").write_text(gitignore)
    assert bool(env_findings(tmp_path)) is flagged


def test_f6_nested_gitignore_and_dir_rule(tmp_path):
    w(tmp_path, "backend/.env", "X=1\n")
    w(tmp_path, "backend/.gitignore", ".env\n")
    w(tmp_path, "config/.env", "X=1\n")
    w(tmp_path, ".gitignore", "config/\n")
    w(tmp_path, "web/.env", "X=1\n")
    assert [f["file"] for f in env_findings(tmp_path)] == ["web/.env"]


def test_f6_example_files_ignored(tmp_path):
    w(tmp_path, ".env.example", "X=1\n")
    assert env_findings(tmp_path) == []


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_f6_tracked_env_is_flagged_even_if_listed(tmp_path):
    w(tmp_path, ".env", "X=1\n")
    w(tmp_path, ".gitignore", ".env\n")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    assert env_findings(tmp_path) == []
    subprocess.run(["git", "add", "-f", ".env"], cwd=tmp_path, check=True)
    (f,) = env_findings(tmp_path)
    assert "tracked" in f["note"]


# F7: fewer false positives, and the query-in-a-variable pattern is seen
def sql_lines(code, tmp_path):
    w(tmp_path, "m.py", code)
    return sorted((f["line"], f["severity"]) for f in security.scan(tmp_path, use_external=False)["findings"] if f["rule"] == "sql-string-built")


def test_f7_lookalikes_not_flagged(tmp_path):
    code = '''
        def f(ctx, parser, x):
            ctx.text(f"hello {x}")
            parser.raw(f"raw {x}")
            text(f"plain function {x}")
    '''
    assert sql_lines(code, tmp_path) == []


def test_f7_real_sql_sources_flagged(tmp_path):
    code = '''
        from sqlalchemy import text
        import sqlalchemy as sa
        def f(session, x, Model):
            session.execute(text(f"SELECT {x}"))
            sa.text("SELECT " + x)
            Model.objects.raw(f"SELECT {x}")
    '''
    assert [s for _, s in sql_lines(code, tmp_path)] == ["high", "high", "high"]


def test_f7_query_in_variable(tmp_path):
    code = '''
        def a(cur, name):
            query = f"SELECT * FROM t WHERE n = '{name}'"
            cur.execute(query)
        def b(cur, name):
            query = f"SELECT * FROM t WHERE n = '{name}'"
            cur.execute(query, (1,))
        def c(cur, name):
            query = "SELECT * FROM t WHERE n = ?"
            cur.execute(query, (name,))
        def d(cur, name):
            query = f"SELECT {name}"
            query = "SELECT 1"
            cur.execute(query)
        def e(cur):
            cur.execute(query)  # a different function's variable is not this one's
    '''
    assert sql_lines(code, tmp_path) == [(4, "high"), (7, "medium")]


def test_f7_shell_severity(tmp_path):
    code = '''
        import os, subprocess
        def f(cmd):
            os.system("clear")
            os.system(cmd)
            subprocess.run("ls", shell=True)
            subprocess.run(cmd, shell=True)
    '''
    w(tmp_path, "m.py", code)
    got = sorted((f["line"], f["severity"]) for f in security.scan(tmp_path, use_external=False)["findings"] if f["rule"] == "shell-true")
    # 0.2.4: a fixed command string lets no outside input reach the shell, so it is no longer reported
    assert got == [(5, "high"), (7, "high")]


# F8: dependency inventory
def pins(root):
    return sorted((e, n, v) for e, n, v in deps.inventory(root))


def test_f8_requirements_extras_and_names(tmp_path):
    w(tmp_path, "requirements.txt", "uvicorn[standard]==0.20.0\nPyYAML==6.0\nmy_pkg.name==1.0 ; python_version > '3.8'\nflask>=2\n# x==1\n")
    assert pins(tmp_path) == [("PyPI", "my-pkg-name", "1.0"), ("PyPI", "pyyaml", "6.0"), ("PyPI", "uvicorn", "0.20.0")]


def test_f8_pyproject_and_pipfile(tmp_path):
    w(tmp_path, "pyproject.toml", '[project]\ndependencies = ["requests==2.31.0", "uvicorn[standard]==0.20.0; python_version >= \'3.9\'", "rich>=13"]\n')
    w(tmp_path, "Pipfile", '[packages]\ndjango = "==4.2.1"\nflask = "*"\n')
    w(tmp_path, "Pipfile.lock", json.dumps({"default": {"click": {"version": "==8.1.3"}}, "develop": {"pytest": {"version": "==7.4.0"}}}))
    assert pins(tmp_path) == [("PyPI", "click", "8.1.3"), ("PyPI", "django", "4.2.1"), ("PyPI", "pytest", "7.4.0"),
                              ("PyPI", "requests", "2.31.0"), ("PyPI", "uvicorn", "0.20.0")]


def test_f8_poetry_lock(tmp_path):
    w(tmp_path, "poetry.lock", '[[package]]\nname = "Requests"\nversion = "2.31.0"\ndescription = "x"\n\n[[package]]\nname = "idna"\nversion = "3.4"\n\n[metadata]\nlock-version = "2.0"\n')
    assert pins(tmp_path) == [("PyPI", "idna", "3.4"), ("PyPI", "requests", "2.31.0")]


def test_f8_npm_lock_versions(tmp_path):
    w(tmp_path, "v3/package-lock.json", json.dumps({"lockfileVersion": 3, "packages": {"": {}, "node_modules/left-pad": {"version": "1.3.0"}, "node_modules/a/node_modules/b": {"version": "2.0.0"}}}))
    w(tmp_path, "v1/package-lock.json", json.dumps({"lockfileVersion": 1, "dependencies": {"lodash": {"version": "4.17.20", "dependencies": {"inner": {"version": "1.0.0"}}}, "local": {"version": "file:../x"}}}))
    assert pins(tmp_path) == [("npm", "b", "2.0.0"), ("npm", "inner", "1.0.0"), ("npm", "left-pad", "1.3.0"), ("npm", "lodash", "4.17.20")]


def test_f8_yarn_lock(tmp_path):
    w(tmp_path, "yarn.lock", '''# yarn lockfile v1\n\n"@babel/code-frame@^7.0.0", "@babel/code-frame@^7.8.3":\n  version "7.12.13"\n  resolved "https://x"\n\nlodash@^4.17.15, lodash@^4.17.19:\n  version "4.17.21"\n''')
    w(tmp_path, "berry/yarn.lock", '''__metadata:\n  version: 6\n\n"lodash@npm:^4.17.21":\n  version: 4.17.21\n\n"proj@workspace:.":\n  version: 0.0.0-use.local\n''')
    assert pins(tmp_path) == [("npm", "@babel/code-frame", "7.12.13"), ("npm", "lodash", "4.17.21")]


def test_f8_pnpm_lock(tmp_path):
    w(tmp_path, "v6/pnpm-lock.yaml", "lockfileVersion: '6.0'\n\npackages:\n\n  /lodash@4.17.21:\n    resolution: {}\n  /@babel/core@7.0.0(react@18.2.0):\n    resolution: {}\n")
    w(tmp_path, "v9/pnpm-lock.yaml", "lockfileVersion: '9.0'\n\npackages:\n\n  express@4.18.2:\n    resolution: {}\n  '@scope/pkg@1.2.3':\n    resolution: {}\n\nsnapshots:\n\n  express@4.18.2: {}\n  other@9.9.9: {}\n")
    w(tmp_path, "v5/pnpm-lock.yaml", "lockfileVersion: 5.4\n\npackages:\n\n  /react-dom/18.2.0_react@18.2.0:\n    resolution: {}\n  /@types/node/18.0.0:\n    resolution: {}\n")
    assert pins(tmp_path) == [("npm", "@babel/core", "7.0.0"), ("npm", "@scope/pkg", "1.2.3"), ("npm", "@types/node", "18.0.0"),
                              ("npm", "express", "4.18.2"), ("npm", "lodash", "4.17.21"), ("npm", "react-dom", "18.2.0")]


def test_f8_notes_name_what_was_read_and_skipped(tmp_path):
    w(tmp_path, "Cargo.lock", "[[package]]\nname = \"x\"\n")
    w(tmp_path, "web/package.json", "{}")
    r = deps.scan(tmp_path, offline=True)
    assert r["packages"] == 0 and r["manifests_read"] == []
    assert "Cargo.lock" in r["manifests_not_supported"]
    assert any("package.json without a lock file" in x for x in r["manifests_not_supported"])
    assert any("Seen but not read" in n for n in r["notes"]) and any("Read:" in n for n in r["notes"])


# F9: bandit skips vendored folders, filters results, and says when it timed out
def test_f9_bandit_args_and_filtering(tmp_path, monkeypatch):
    out = {"results": [
        {"filename": "./app/x.py", "line_number": 3, "test_id": "B101", "issue_severity": "LOW", "issue_text": "assert"},
        {"filename": "./.venv/lib/y.py", "line_number": 1, "test_id": "B102", "issue_severity": "HIGH", "issue_text": "exec"},
        {"filename": "./tests/test_a.py", "line_number": 1, "test_id": "B101", "issue_severity": "LOW", "issue_text": "assert"},
    ]}
    calls = []
    monkeypatch.setattr(security, "which", lambda t: "/bin/bandit" if t == "bandit" else None)
    monkeypatch.setattr(security, "run_tool", lambda cmd, cwd, timeout=120: (calls.append(cmd), (1, json.dumps(out)))[1])
    r = security.scan(tmp_path, use_external=True)
    x = calls[0][calls[0].index("-x") + 1]
    assert "/.venv/" in x and "/node_modules/" in x and "/env/" in x
    assert [f["file"] for f in r["findings"] if f["rule_id"] == "bandit"] == ["app/x.py"]


def test_f9_bandit_timeout_note(tmp_path, monkeypatch):
    monkeypatch.setattr(security, "which", lambda t: "/bin/bandit" if t == "bandit" else None)
    monkeypatch.setattr(security, "run_tool", lambda cmd, cwd, timeout=120: (None, "timeout"))
    r = security.scan(tmp_path, use_external=True)
    assert any("bandit timed out after 180 s" in n for n in r["notes"])
    assert not any("could not be parsed" in n for n in r["notes"])


# F10: no accidental scan of the working folder, the home folder or the filesystem root
def test_f10_empty_path(monkeypatch):
    for bad in ("", "   ", None):
        with pytest.raises(ValueError):
            resolve_project(bad)


def test_f10_home_and_root_refused_without_allow_list(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "_home", lambda: tmp_path)
    with pytest.raises(PermissionError):
        resolve_project(tmp_path)
    with pytest.raises(PermissionError):
        resolve_project(tmp_path.anchor or "/")
    sub = tmp_path / "proj"
    sub.mkdir()
    assert resolve_project(sub) == sub.resolve()
    monkeypatch.setenv("REPO_AUTOPSY_ROOTS", str(tmp_path))
    assert resolve_project(tmp_path) == tmp_path.resolve()
