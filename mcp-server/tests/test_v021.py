"""Regression tests for the findings of the CARBON assessment of 0.2.0 (F-C1 to F-C8)."""
import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from mcp.client import Client

import repo_autopsy_mcp
from repo_autopsy_mcp import common, complexity, secrets_scan, security
from repo_autopsy_mcp.server import mcp

from conftest import w

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"


def _clean_env():
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["PYTHONPATH"] = str(SRC)
    return env


# F-C1: a named pipe must not hang the walk
@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="named pipes need a POSIX system")
def test_fc1_named_pipe_is_skipped_not_read(tmp_path):
    w(tmp_path, "ok.py", "def f(x):\n    return x\n")
    os.mkfifo(tmp_path / "pipe.py")
    code = (
        "import sys, json\n"
        "from pathlib import Path\n"
        "from repo_autopsy_mcp import complexity, secrets_scan\n"
        f"r = complexity.scan(Path(r'{tmp_path}'))\n"
        f"s = secrets_scan.scan(Path(r'{tmp_path}'))\n"
        "print(json.dumps({'functions': r['functions'], 'notes': r['notes'] + s['notes']}))\n"
    )
    done = subprocess.run([sys.executable, "-c", code], env=_clean_env(), capture_output=True, text=True, timeout=30)
    out = json.loads(done.stdout)
    assert out["functions"] == 1
    assert any("special file" in n and "pipe.py" in n for n in out["notes"]), out["notes"]


def test_fc1_read_refuses_non_regular_files(tmp_path):
    assert common.read(tmp_path) == ""  # a directory is not a regular file


# F-C2: a file nested too deeply must not crash the whole security check
def test_fc2_deeply_nested_file_is_skipped_with_a_note(tmp_path):
    w(tmp_path, "deep.py", "f = " + "lambda: " * 2500 + "0\n")
    w(tmp_path, "bad.py", "import subprocess\nsubprocess.run('ls ' + x, shell=True)\n")
    r = security.scan(tmp_path, use_external=False)
    assert any(f["file"] == "bad.py" for f in r["findings"])
    assert not any(f["file"] == "deep.py" for f in r["findings"])


def test_fc2_recursion_in_the_visitor_gives_a_note(monkeypatch):
    def boom(self, tree):
        raise RecursionError
    monkeypatch.setattr(security._PyScan, "visit", boom)
    notes = []
    assert security.scan_python("x.py", "x = 1\n", notes) == []
    assert notes == ["could not analyse x.py: nested too deeply"]


# F-C3: a failing gitleaks is not a clean history
@pytest.fixture
def git_project(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    monkeypatch.setattr(secrets_scan, "which", lambda t: "/x/gitleaks")
    return tmp_path


def _history(root, monkeypatch, rc, out):
    monkeypatch.setattr(secrets_scan, "run_tool", lambda cmd, cwd, timeout=120: (rc, out))
    notes = []
    return secrets_scan._history_findings(root, True, notes), notes


@pytest.mark.parametrize("rc,out", [(126, ""), (2, "boom"), (127, ""), (1, ""), (None, "timeout"), (None, "No such file")])
def test_fc3_failure_is_not_reported_as_clean(git_project, monkeypatch, rc, out):
    found, notes = _history(git_project, monkeypatch, rc, out)
    assert found is None
    assert notes and "git history was not scanned" in notes[0]


def test_fc3_timeout_note_says_timeout(git_project, monkeypatch):
    _, notes = _history(git_project, monkeypatch, None, "timeout")
    assert "timed out" in notes[0]


def test_fc3_clean_and_leaking_runs_still_work(git_project, monkeypatch):
    assert _history(git_project, monkeypatch, 0, "") == ([], [])
    assert _history(git_project, monkeypatch, 0, "[]") == ([], [])
    found, notes = _history(git_project, monkeypatch, 1, '[{"RuleID": "aws", "File": "a.py", "StartLine": 3, "Commit": "abcdef123456"}]')
    assert found == [{"rule": "aws", "file": "a.py", "line": 3, "commit": "abcdef12"}] and notes == []


@pytest.mark.parametrize("out", ['{"a": 1}', "null", '"text"', "not json"])
def test_fc4_wrong_shaped_gitleaks_output_gives_a_note(git_project, monkeypatch, out):
    found, notes = _history(git_project, monkeypatch, 0, out)
    assert found is None and "could not be parsed" in notes[0]


# F-C4: wrong-shaped bandit or semgrep output must not crash the tool
@pytest.mark.parametrize("out", [
    "[]",
    "null",
    '{"results": null}',
    '{"results": [{}]}',
    '{"results": [{"test_id": "B1", "issue_severity": null, "filename": "a.py", "line_number": 1, "issue_text": "x"}]}',
    "not json",
])
def test_fc4_wrong_shaped_bandit_output_gives_a_note(tmp_path, monkeypatch, out):
    monkeypatch.setattr(security, "which", lambda t: "/x/bandit" if t == "bandit" else None)
    monkeypatch.setattr(security, "run_tool", lambda cmd, cwd, timeout=120: (1, out))
    notes = []
    assert security.external(tmp_path, notes, True) is not None
    assert any("bandit ran but its output could not be parsed" in n and "exit code 1" in n for n in notes), notes


def test_fc4_wrong_shaped_semgrep_output_gives_a_note(tmp_path, monkeypatch):
    monkeypatch.setenv("REPO_AUTOPSY_SEMGREP_CONFIG", "p/security-audit")
    monkeypatch.setattr(security, "which", lambda t: "/x/semgrep" if t == "semgrep" else None)
    monkeypatch.setattr(security, "run_tool", lambda cmd, cwd, timeout=120: (0, "[]"))
    notes = []
    security.external(tmp_path, notes, True, offline=False)
    assert any("semgrep ran but its output could not be parsed" in n for n in notes), notes


# F-C5: passwords with symbols
def _generic(text):
    return [f for f in secrets_scan._text_findings("a.py", text) if f["rule"] == "generic-assignment"]


@pytest.mark.parametrize("line", [
    'PASSWORD = "S3cr3tPassw0rd!xyz"',
    "password: 'Qw8$mLp2#zXv9Rt4'",
    'secret = "Zk4@nV8&pQ2*rT6w"',
    'API_KEY = "abcdEFGH98765432wxyz"',
])
def test_fc5_real_looking_values_are_found(line):
    assert len(_generic(line + "\n")) == 1


@pytest.mark.parametrize("line", [
    'token = "request.headers.authorization"',
    'password = "{{ vault.password_value }}"',
    'password = "${DATABASE_PASSWORD_VALUE}"',
    'api_key = "os.environ.get_key_value"',
    'password = "enter your password here please"',
    'PASSWORD = "changeme!changeme!changeme"',
    'secret = "<your-secret-goes-here!>"',
    'password = "short!1"',
    'token: "$GITHUB_TOKEN_FROM_CI"',
    'password = "$DB_PASSWORD_FROM_ENV"',
    'secret = "%DATABASE_SECRET_NAME%"',
    'password = "^(?=.*[A-Z])(?=.*[0-9]).{16,}$"',
    'password: "must-be-at-least-16-chars!"',
    'token = "Bearer?access_token_value_here"',
    "api_key = 'process.env.API_KEY_SECRET!'",
    'token = "https://example.org/oauth/token?x=1"',
])
def test_fc5_names_templates_and_placeholders_stay_quiet(line):
    assert _generic(line + "\n") == []


# F-C6: one version everywhere
def _pyproject_version():
    return re.search(r'^version\s*=\s*"([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M).group(1)


def test_fc6_versions_agree():
    assert repo_autopsy_mcp.FALLBACK_VERSION == _pyproject_version()
    assert repo_autopsy_mcp.__version__ == _pyproject_version()
    assert re.search(rf"^# repo-autopsy-mcp \(v{re.escape(_pyproject_version())}\)", (ROOT / "README.md").read_text(encoding="utf-8"), re.M)


def test_fc6_server_reports_its_version():
    async def go():
        async with Client(mcp) as c:
            return c.server_info.version
    assert asyncio.run(go()) == repo_autopsy_mcp.__version__


# F-C7: long path
def test_fc7_long_path_gives_a_short_message():
    """Linux reports 'File name too long'; Windows says the folder does not exist. Either way the message must not echo the whole path."""
    for long_path in ("/" + "a" * 5000, "a" * 5000, "C:\\" + "a" * 5000):
        with pytest.raises(ValueError) as e:
            common.resolve_project(long_path)
        assert len(str(e.value)) < 400, str(e.value)[:80]


# F-C8: scripts run from a checkout without installing the package
@pytest.mark.parametrize("script", ["check_t4.py", "check_task.py"])
def test_fc8_scripts_print_usage_without_installing(script, tmp_path):
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--help"], cwd=tmp_path, env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"},
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 0 and "usage:" in done.stdout
