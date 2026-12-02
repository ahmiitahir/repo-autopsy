"""0.1.2: semgrep only on request, plain arguments for the claims checker, fewer false positives on hash and urlopen."""
import asyncio
import json

import pytest
from mcp.client import Client

from conftest import w
from repo_autopsy_mcp import claims, security
from repo_autopsy_mcp.server import mcp


def call(tool, args):
    async def go():
        async with Client(mcp) as c:
            return await c.call_tool(tool, args)
    return asyncio.run(go())


def text_of(r):
    return " ".join(getattr(c, "text", "") for c in r.content)


def data_of(r):
    return json.loads(text_of(r))


# ---- semgrep runs only when REPO_AUTOPSY_SEMGREP_CONFIG is set -------------------------------------------------
class FakeRun:
    def __init__(self):
        self.calls = []

    def __call__(self, cmd, cwd, timeout=120):
        self.calls.append(cmd)
        return 0, json.dumps({"results": []})


def _tools(monkeypatch):
    monkeypatch.setattr(security, "which", lambda t: f"/bin/{t}")
    fake = FakeRun()
    monkeypatch.setattr(security, "run_tool", fake)
    return fake


def semgrep_cmds(fake):
    return [c for c in fake.calls if c[0] == "semgrep"]


def test_semgrep_not_run_by_default(tmp_path, monkeypatch):
    fake = _tools(monkeypatch)
    r = security.scan(tmp_path, use_external=True)
    assert semgrep_cmds(fake) == []
    assert any("semgrep" in n and "REPO_AUTOPSY_SEMGREP_CONFIG" in n for n in r["notes"]), r["notes"]


def test_semgrep_not_run_by_default_even_online_and_offline_off(tmp_path, monkeypatch):
    fake = _tools(monkeypatch)
    monkeypatch.setenv("REPO_AUTOPSY_OFFLINE", "0")
    security.scan(tmp_path, use_external=True, offline=False)
    assert semgrep_cmds(fake) == []


def test_semgrep_runs_with_registry_pack_online(tmp_path, monkeypatch):
    fake = _tools(monkeypatch)
    monkeypatch.setenv("REPO_AUTOPSY_SEMGREP_CONFIG", "p/ci")
    security.scan(tmp_path, use_external=True)
    (cmd,) = semgrep_cmds(fake)
    assert "p/ci" in cmd and "--metrics=off" in cmd and "auto" not in cmd and "p/security-audit" not in cmd


def test_semgrep_local_rules_run_offline(tmp_path, monkeypatch):
    rules = tmp_path / "rules"
    rules.mkdir()
    fake = _tools(monkeypatch)
    monkeypatch.setenv("REPO_AUTOPSY_OFFLINE", "1")
    monkeypatch.setenv("REPO_AUTOPSY_SEMGREP_CONFIG", str(rules))
    security.scan(tmp_path, use_external=True)
    (cmd,) = semgrep_cmds(fake)
    assert str(rules) in cmd


def test_semgrep_registry_pack_refused_offline(tmp_path, monkeypatch):
    fake = _tools(monkeypatch)
    monkeypatch.setenv("REPO_AUTOPSY_OFFLINE", "1")
    monkeypatch.setenv("REPO_AUTOPSY_SEMGREP_CONFIG", "p/ci")
    r = security.scan(tmp_path, use_external=True)
    assert semgrep_cmds(fake) == []
    assert any("offline" in n and "semgrep" in n for n in r["notes"])


# ---- verify_architecture_claims takes plain arguments ---------------------------------------------------------
def test_claims_top_level_cited_paths(proj):
    r = call("verify_architecture_claims", {"path": str(proj), "cited_paths": ["app/a.py", "app/nope.py"]})
    assert not r.is_error, text_of(r)
    assert data_of(r)["missing_paths"] == ["app/nope.py"]


def test_claims_top_level_single_string_path(proj):
    r = call("verify_architecture_claims", {"path": str(proj), "cited_paths": "app/nope.py"})
    assert not r.is_error, text_of(r)
    assert data_of(r)["missing_paths"] == ["app/nope.py"]


def test_claims_top_level_components_and_dependencies(proj):
    r = call("verify_architecture_claims", {
        "path": str(proj),
        "components": [{"name": "app", "paths": ["app"]}, {"name": "web", "paths": ["web"]}],
        "dependencies": [{"from": "app", "to": "web", "evidence_paths": ["app/a.py"]}],
    })
    assert not r.is_error, text_of(r)
    d = data_of(r)
    assert d["cited_paths"] == 3 and d["dependency"]["claimed_edges"] == 1 and d["component_file_coverage"] > 0


def test_claims_json_still_works_and_merges(proj):
    r = call("verify_architecture_claims", {"path": str(proj), "claims_json": '{"cited_paths": ["app/nope.py"]}', "cited_paths": ["app/nope2.py"]})
    assert not r.is_error, text_of(r)
    assert data_of(r)["missing_paths"] == ["app/nope.py", "app/nope2.py"]


def test_claims_nothing_given_says_what_to_pass(proj):
    r = call("verify_architecture_claims", {"path": str(proj)})
    assert r.is_error
    assert "cited_paths" in text_of(r) and "components" in text_of(r)


def test_claims_bad_top_level_shape_names_the_field(proj):
    r = call("verify_architecture_claims", {"path": str(proj), "components": [{"name": "x", "paths": [1, 2]}]})
    assert r.is_error and "paths" in text_of(r)


def test_build_claims_does_not_mutate_inputs():
    comps = [{"name": "a", "paths": ["a"]}]
    claims.build_claims(None, ["x"], comps, None)
    assert comps == [{"name": "a", "paths": ["a"]}]


# ---- X-HASH: a file checksum is not a security finding ----------------------------------------------------------
def hits(code, rule):
    return [f for f in security.scan_python("m.py", code) if f["rule"] == rule]


@pytest.mark.parametrize("code", [
    "import hashlib\ndef h(p):\n    return hashlib.sha1(p.read_bytes()).hexdigest()\n",
    "import hashlib\ndef digest(path):\n    return hashlib.md5(open(path, 'rb').read()).hexdigest()\n",
    "import hashlib\ndef f(b):\n    return hashlib.md5(b, usedforsecurity=False).hexdigest()\n",
    "import hashlib\ndef cache_key(url):\n    return hashlib.md5(url.encode()).hexdigest()\n",
])
def test_weak_hash_not_flagged_for_checksums(code):
    assert hits(code, "weak-hash") == []


@pytest.mark.parametrize("code", [
    "import hashlib\ndef store(password):\n    return hashlib.md5(password.encode()).hexdigest()\n",
    "import hashlib\ndef make_token(user):\n    return hashlib.sha1(user.encode()).hexdigest()\n",
    "import hashlib\ndef f(user):\n    pw_hash = hashlib.md5(user.pw.encode()).hexdigest()\n    return pw_hash\n",
    "import hashlib\ndef f(request):\n    return hashlib.sha1(request.form['passwd'].encode()).hexdigest()\n",
])
def test_weak_hash_still_flagged_for_security_use(code):
    assert len(hits(code, "weak-hash")) == 1


# ---- X6: urlopen on a fixed URL is not a finding ----------------------------------------------------------------
@pytest.mark.parametrize("code", [
    'import urllib.request\nURL = "https://api.osv.dev/v1/q"\ndef f(body):\n    req = urllib.request.Request(URL, data=body)\n    return urllib.request.urlopen(req)\n',
    'import urllib.request\ndef f(body):\n    req = urllib.request.Request("https://api.osv.dev/v1/q", data=body)\n    return urllib.request.urlopen(req, timeout=5)\n',
    'from urllib.request import urlopen, Request\ndef f():\n    return urlopen(Request("https://example.org/x"))\n',
    'import urllib.request\nBASE = "https://example.org"\ndef f():\n    u = BASE + "/x"\n    return urllib.request.urlopen(u)\n',
])
def test_urlopen_fixed_url_not_flagged(code):
    assert hits(code, "urlopen-dynamic") == []


@pytest.mark.parametrize("code", [
    "import urllib.request\ndef f(url):\n    return urllib.request.urlopen(url)\n",
    "import urllib.request\ndef f(url):\n    req = urllib.request.Request(url)\n    return urllib.request.urlopen(req)\n",
    'import urllib.request\ndef f(host):\n    return urllib.request.urlopen(f"https://{host}/x")\n',
    "import urllib.request\ndef f(req):\n    return urllib.request.urlopen(req)\n",
    # a parameter or loop variable hides a fixed module-level name of the same name
    'import urllib.request\nurl = "https://example.org"\ndef f(url):\n    return urllib.request.urlopen(url)\n',
    'import urllib.request\nu = "https://example.org"\ndef f(urls):\n    for u in urls:\n        urllib.request.urlopen(u)\n',
])
def test_urlopen_dynamic_url_still_flagged(code):
    assert len(hits(code, "urlopen-dynamic")) == 1


# ---- the server's own source passes its own two false-positive rules -------------------------------------------------
def test_own_source_has_no_weak_hash_or_urlopen_findings():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    found = []
    for p in list((root / "src").rglob("*.py")) + list((root / "scripts").rglob("*.py")):
        found += [(p.name, f["rule"], f["line"]) for f in security.scan_python(p.name, p.read_text(encoding="utf-8")) if f["rule"] in ("weak-hash", "urlopen-dynamic")]
    assert found == []
