import textwrap
import pytest


def w(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(textwrap.dedent(text))


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """Tests start with no offline switch, allow-list or semgrep config in the environment."""
    for k in ("REPO_AUTOPSY_OFFLINE", "REPO_AUTOPSY_ROOTS", "REPO_AUTOPSY_SEMGREP_CONFIG"):
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def proj(tmp_path):
    w(tmp_path, "app/__init__.py", "")
    w(tmp_path, "app/a.py", "from app import b\n\ndef f():\n    return b.g()\n")
    w(tmp_path, "app/b.py", "from app import a\n\ndef g():\n    return a.f\n")
    w(tmp_path, "app/c.py", "def clean():\n    return 1\n")
    branches = "\n".join(f"    if x == {i}:\n        return {i}" for i in range(12))
    w(tmp_path, "app/big.py", f"def big(x):\n{branches}\n    return -1\n")
    w(tmp_path, "app/db.py", '''
        import os, pickle, subprocess, hashlib
        def q(cur, name):
            cur.execute(f"SELECT * FROM t WHERE n = '{name}'")
            cur.execute("SELECT * FROM t WHERE n = ?", (name,))
            eval(name)
            subprocess.run(name, shell=True)
            pickle.loads(name)
            hashlib.sha1(b"x")
        ''')
    w(tmp_path, "web/log.js", "console.log('user ' + name + ' failed');\nconst x = eval(s);\nel.innerHTML = s;\n")
    w(tmp_path, "settings.py", "INSTALLED_APPS = []\nREST_FRAMEWORK = {}\n")
    w(tmp_path, "keys.py", 'AWS = "AKIAABCDEFGHIJKLMNOP"\npassword = "changeme-example-value-1234"\n')
    w(tmp_path, ".env", "X=1\n")
    w(tmp_path, "requirements.txt", "flask==2.0.0\n# comment\nrequests==2.25.0\n")
    w(tmp_path, "tests/test_a.py", 'def test_x():\n    token = "AKIAABCDEFGHIJKLMNOP"\n')
    return tmp_path
