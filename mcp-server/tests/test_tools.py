import json
import pytest
from repo_autopsy_mcp import claims, complexity, cycles, deps, report, secrets_scan, security
from repo_autopsy_mcp.common import resolve_project


def test_complexity_finds_big_function(proj):
    r = complexity.scan(proj)
    assert r["over_limit_count"] == 1 and r["worst"][0]["function"] == "big" and r["worst"][0]["complexity"] == 13


def test_complexity_excludes_tests(proj):
    assert all("tests/" not in f["file"] for f in complexity.scan(proj, limit=0, top=100)["worst"])


def test_cycle_detected(proj):
    r = cycles.scan(proj)
    assert r["cycles"] == 1 and set(r["cycle_members"][0]) == {"app/a.py", "app/b.py"}


def test_security_rules(proj):
    r = security.scan(proj, use_external=False)
    ids = {(f["rule"], f["file"]) for f in r["findings"]}
    assert ("sql-string-built", "app/db.py") in ids and ("eval-exec", "app/db.py") in ids
    assert ("shell-true", "app/db.py") in ids and ("pickle-load", "app/db.py") in ids
    assert ("format-string-log", "web/log.js") in ids and ("html-injection", "web/log.js") in ids
    assert ("drf-no-throttle", "settings.py") in ids
    # the parameterized query must not be flagged
    assert sum(1 for f in r["findings"] if f["rule"] == "sql-string-built") == 1


def test_secrets_masked_and_filtered(proj):
    r = secrets_scan.scan(proj, use_gitleaks=False)
    rules = {f["rule"] for f in r["findings"]}
    assert "aws-access-key-id" in rules and "env-file-not-ignored" in rules
    assert "generic-assignment" not in rules  # placeholder value skipped
    assert all("ABCDEFGHIJKLMNOP" not in json.dumps(f) for f in r["findings"])  # never the full value
    assert all(f["file"] != "tests/test_a.py" for f in r["findings"])  # test files skipped by default


def test_deps_offline(proj):
    r = deps.scan(proj, offline=True)
    assert r["packages"] == 2 and r["checked"] is False


def test_deps_osv_mock(proj, monkeypatch):
    monkeypatch.setattr(deps, "osv_query", lambda pk: {k: ["GHSA-x"] for k in pk if k[1] == "flask"})
    r = deps.scan(proj, offline=False)
    assert r["checked"] and r["vulnerable_total"] == 1 and r["vulnerable"][0]["name"] == "flask"


def test_claims(proj):
    c = {"components": [{"name": "app", "paths": ["app"]}, {"name": "ghost", "paths": ["nope/x.py"]}],
         "dependencies": [{"from": "web", "to": "app", "evidence_paths": ["web/log.js"]}]}
    r = claims.verify(proj, c)
    assert "nope/x.py" in r["missing_paths"] and r["missing_path_rate"] > 0
    assert r["dependency"]["claimed_edges"] == 1 and r["dependency"]["precision"] == 0.0


def test_report(proj):
    r = report.run(proj, offline=True, use_external=False)
    assert r["status"]["complexity"] == "fix" and r["status"]["cycles"] == "fix" and r["status"]["dependencies"] == "not-checked"
    assert r["to_fix_first"]


def test_path_must_be_directory(tmp_path):
    with pytest.raises(ValueError):
        resolve_project(tmp_path / "missing")


def test_allowed_roots(tmp_path, monkeypatch):
    other = tmp_path / "other"; other.mkdir()
    ok = tmp_path / "ok"; ok.mkdir()
    monkeypatch.setenv("REPO_AUTOPSY_ROOTS", str(ok))
    resolve_project(ok)
    with pytest.raises(PermissionError):
        resolve_project(other)


def test_sql_with_bound_params_is_medium(tmp_path):
    (tmp_path / "a.py").write_text('def q(c, w, v):\n    c.execute(f"SELECT * FROM t {w}", (v,))\n    c.execute(f"SELECT * FROM t {w}")\n')
    r = security.scan(tmp_path, use_external=False)
    assert sorted(f["severity"] for f in r["findings"]) == ["high", "medium"]
