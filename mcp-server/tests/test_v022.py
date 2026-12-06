"""0.2.2: the generic secret rule also finds prefixed names (DB_PASSWORD, githubToken), quoted keys ("password": "...") and Django-style
SECRET_KEY, with a randomness gate on the value. The case lists below are the labelled set the change was measured on: every
positive must be found, every negative must stay quiet, and the plain 0.2.1 rule must still find what it found."""
import pytest

from repo_autopsy_mcp import secrets_scan


def _generic(text, rel="app.py", wide=True):
    return [f for f in secrets_scan._text_findings(rel, text + "\n", wide=wide) if f["rule"] == "generic-assignment"]


# found by the wider rule only (the plain rule misses them)
WIDE_POSITIVES = [
    '{"db_password": "Rt7vK2mQ9xLw4ZpB8nYs"}',
    'DATABASE_PASSWORD="q3Wz8Kd2Lm9Xv5Tb7Rn1"',
    "STRIPE_SECRET: 'h4Jk9Lp2Qw7Xc5Vb8Nm3'",
    "'client_secret': 'Zt6Yu1Io8Pa3Sd5Fg9Hj'",
    '  "apiKey": "d41d8cd98f00b204e9800998ecf8427e"',
    'AUTH_TOKEN: "m8Nb3Vc6Xz1Lk9Jh5Gf2"',
    'const githubToken = "k2L9m4N7p1Q5r8S3t6U0";',
    'export SLACK_BOT_TOKEN="Bq5Wr8Te2Yu7Io1Pa4Sd"',
    'private static final String DB_PASSWORD = "Tg7Yh2Uj9Ik4Ol1Pa6Sd";',
    '$config["api_secret"] = "Mn3Bv6Cx9Zl2Kj5Hg8Fd";',
    'AWS_SECRET_ACCESS_KEY = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYzq"',
    'MYSQL_ROOT_PASSWORD: "x7Qp2Lm9Vc4Zr8Tn1Wk"',
    'headers = {"X-Api-Key": "Pl8Km5Nj2Bh9Vg4Cf7Xd"}',
    "GOOGLE_CLIENT_SECRET='Gh6Jk3Lz9Xc2Vb5Nm8Qw'",
    '  "adminPassword": "Lk9Jh4Gf7Ds2Aq5Wz8Xc"',
    "SECRET_KEY = 'g5=wmk+q#4dn)lf)$kjmyrj=036jd7&+5#&wvp3#z6z!-pcyo^'",
    'self.__x_api_key = "5b1e9c3a-77d2-4f08-9a64-c2d81e0f3b57"',
    'STRIPE_SECRET_KEY = "sk-live-9fJ2kQ8wZ3xT7bN1pR4sV6yU0aC5dE2gH"',
]

# found by the plain 0.2.1 rule: must still be found
OLD_POSITIVES = [
    'password = "Xk9fQ2mV8rLp3TzW7yB"',
    'API_KEY = "abcdEFGH98765432wxyz"',
    "password: 'Qw8$mLp2#zXv9Rt4'",
    'jwt-secret: "a8f3k2m9x1q7w5z0p4n6r2"',
    'redis.password = "Hn4Jm7Kl2Pq9Wx5Zc8Vb"',
]

NEGATIVES = [
    'PASSWORD_FIELD = "password_confirmation_field"',
    'token_type = "authorization_bearer_token"',
    'secret_name = "projects/x/secrets/my-secret-name"',
    'api_key_header = "X-Api-Key-Header-Name"',
    'TOKEN_URL = "https://auth.example.com/oauth/token"',
    'password_hash_algorithm = "pbkdf2_sha256_default"',
    'token_file = "/etc/ssl/certs/token_file_path"',
    'const tokenKey = "auth_token_storage_key_v2"',
    'token: "00000000-0000-0000-0000-000000000000"',
    'api_key: "your-api-key-goes-here-1234"',
    'client_secret = "<CLIENT_SECRET_VALUE_HERE>"',
    'github_token = "${{ secrets.GITHUB_TOKEN }}"',
    'password: "%(db_password_value)s"',
    'passwordResetTokenExpiry = "86400000000000000"',
    'const SESSION_SECRET_PLACEHOLDER = "replace-me-with-a-long-random-string"',
    '"hashed_secret": "cf2df5963beaaef991ef44382c6eeda2291dd3ac",',
    '"tokenizer_sha256": "6d56a5c681da15d38fb9f883016f86fa0638176e3f748a0acf5c7ba02725679b"',
    'jwtToken: "/wp-json/jwt-auth/v1/token",',
    'JWT_ACCESS_SECRET: "REPLACE-WITH-REAL-SECRET-MIN-32-CHARS"',
    'process.env.JWT_ACCESS_SECRET = "dev-access-secret-change-in-prod";',
    '"secretHex": "3132333435363738393031323334353637383930"',
    'ANTHROPIC_API_KEY: "sentinel-not-a-key",',
    'refresh_url = "api/v1/auth/token/refresh/"',
]


@pytest.mark.parametrize("line", WIDE_POSITIVES)
def test_wider_rule_finds_it_and_the_plain_rule_did_not(line):
    assert len(_generic(line)) == 1, line
    assert _generic(line, wide=False) == [], "expected a case only the wider rule finds: " + line


@pytest.mark.parametrize("line", OLD_POSITIVES)
def test_plain_rule_findings_are_kept(line):
    assert len(_generic(line)) == 1
    assert len(_generic(line, wide=False)) == 1


@pytest.mark.parametrize("line", NEGATIVES)
def test_benign_lines_stay_quiet(line):
    assert _generic(line) == [], line


def test_one_finding_per_line_even_when_two_rules_match():
    # a GitHub token in a variable called GITHUB_TOKEN: the specific rule fires, the wider generic rule adds nothing
    hits = secrets_scan._text_findings("a.js", "const GITHUB_TOKEN = 'ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8" + "';\n")
    assert [h["rule"] for h in hits] == ["github-token"]


def test_prose_files_are_not_scanned_by_the_wider_rule():
    line = '"password": "Rt7vK2mQ9xLw4ZpB8nYs"'
    assert _generic(line, rel="README.md") == []
    assert _generic(line, rel="docs/guide.rst") == []
    assert len(_generic(line, rel="config.json")) == 1


def test_wider_findings_are_medium_severity_low_confidence_and_masked():
    f = _generic('DATABASE_PASSWORD="q3Wz8Kd2Lm9Xv5Tb7Rn1"')[0]
    assert f["severity"] == "medium" and f["confidence"] == "low"
    assert f["masked"] == "q3Wz******" and "Xv5Tb7" not in str(f)


def test_scan_reports_a_prefixed_name_in_a_real_tree(tmp_path):
    (tmp_path / "settings.py").write_text('DB_PASSWORD = "Tg7Yh2Uj9Ik4Ol1Pa6Sd"\n', encoding="utf-8")
    (tmp_path / "README.md").write_text('DB_PASSWORD = "Tg7Yh2Uj9Ik4Ol1Pa6Sd"\n', encoding="utf-8")
    found = [f for f in secrets_scan.scan(tmp_path, use_gitleaks=False)["findings"] if f["rule"] == "generic-assignment"]
    assert [f["file"] for f in found] == ["settings.py"]
