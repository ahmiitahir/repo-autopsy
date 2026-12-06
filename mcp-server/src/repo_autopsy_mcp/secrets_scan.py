"""Secret scan of the working tree. Values are never returned in full. Git history needs gitleaks (optional)."""
import json
import math
import re
from pathlib import Path

from .common import Skips, is_test, read, run_tool, tool_failure_note, walk, which

PATTERNS = [
    ("aws-access-key-id", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"), "high"),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"), "high"),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"), "high"),
    ("stripe-live-key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{16,}\b"), "high"),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "high"),
    ("private-key-block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY"), "high"),
    ("generic-assignment", re.compile(r"""(?i)\b(?:api[_-]?key|secret|token|passwd|password)\b\s*[:=]\s*["']([^\s"'\\]{16,})["']"""), "medium"),
]
# 0.2.2: the same rule for names the plain rule misses: a prefix or suffix on the name (DB_PASSWORD, githubToken, jwt-secret),
# a quoted key ("password": "..."), an index (config["api_secret"] = "..."). Because the name is looser, the value must also look random (see _looks_random).
WIDE_ASSIGNMENT = re.compile(r"""(?i)(?<![A-Za-z0-9])[A-Za-z0-9_.-]*(?:api[_-]?key|secret|token|passwd|password)[A-Za-z0-9_.-]*["']?\]?\s*[:=]\s*["']([^\s"'\\]{16,})["']""")
PLAIN_VALUE = re.compile(r"[A-Za-z0-9_\-/+=]{16,}")  # the original value alphabet
SYMBOL_VALUE = re.compile(r"[!@#$%^&*]")  # a value outside that alphabet counts only if it holds a symbol, a letter and a digit
NOT_A_PASSWORD = re.compile(r"^\$|^%.*%$|\(\?|\[[^\]]*\]|process\.env|^[A-Za-z]+(?:-[A-Za-z0-9]+){2,}!*$")  # variable reference, regex, kebab-case phrase
TEMPLATE = re.compile(r"\{\{|\$\{|\$\(|%\(|%s|\{\w*\}")
def _entropy(v):
    return -sum(v.count(c) / len(v) * math.log2(v.count(c) / len(v)) for c in set(v))


UUID_VALUE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
NOT_A_SECRET_NAME = re.compile(r"(?i)hash|digest|checksum|sha\d*|md5|etag|fingerprint")  # a field that holds a hash is not a secret
DOC_SUFFIXES = (".md", ".rst", ".txt", ".adoc")  # prose is full of example values; the wider rule is for code and config


def _looks_random(val):
    """Used only by the wider rule. A UUID counts. Otherwise: a digit and a letter, entropy of at least 3.3 bits per character, not a
    lower-case or rooted path, and a value with symbols such as ! @ # $ counts at that point. A value made of words joined by - or _ must
    contain a longest piece that itself mixes letters and digits (so 'sk-live-9fJ2...' counts, 'pbkdf2_sha256_default' does not)."""
    if UUID_VALUE.fullmatch(val):
        return True
    if not (re.search(r"\d", val) and re.search(r"[A-Za-z]", val)) or _entropy(val) < 3.3:
        return False
    if "/" in val and (val.startswith("/") or val == val.lower()):
        return False
    if re.search(r"[!@#$%^&*()]", val):
        return True
    core = max(re.split(r"[-_]", val), key=len)
    return bool(re.search(r"\d", core) and re.search(r"[A-Za-z]", core))


def _symbol_secret(val):
    """True for a value outside the plain alphabet that looks like a real password: symbol, letter and digit, not a reference or a pattern."""
    return bool(SYMBOL_VALUE.search(val) and re.search(r"[A-Za-z]", val) and re.search(r"\d", val) and not NOT_A_PASSWORD.search(val))


PLACEHOLDER = re.compile(r"(?i)example|your[_-]|xxx|changeme|dummy|placeholder|sample|test|<.*>|\*{3,}|0{8,}|1234")
SKIP_NAMES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Pipfile.lock"}


def _glob_to_regex(g):
    out, i = [], 0
    while i < len(g):
        c = g[i]
        if g.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
            continue
        if g.startswith("**", i):
            out.append(".*")
            i += 2
            continue
        if c == "*":
            out.append("[^/]*")
        elif c == "?":
            out.append("[^/]")
        elif c == "[":
            j = g.find("]", i + 1)
            if j > i + 1:
                body = g[i + 1:j].replace("\\", "\\\\")
                out.append("[" + ("^" + body[1:] if body[:1] == "!" else body) + "]")
                i = j + 1
                continue
            out.append(re.escape(c))
        elif c == "\\" and i + 1 < len(g):
            out.append(re.escape(g[i + 1]))
            i += 1
        else:
            out.append(re.escape(c))
        i += 1
    return "".join(out)


def gitignore_rules(text):
    """Parse .gitignore text into (negated, directory_only, compiled regex) rules. Simplified: no trailing-space escapes."""
    rules = []
    for raw in text.splitlines():
        line = raw.rstrip("\r\n").rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        neg = line.startswith("!")
        if neg:
            line = line[1:]
        dir_only = line.endswith("/")
        line = line.rstrip("/")
        anchored = line.startswith("/") or "/" in line
        line = line.lstrip("/")
        if not line:
            continue
        rules.append((neg, dir_only, re.compile(("^" if anchored else "^(?:.*/)?") + _glob_to_regex(line) + "$")))
    return rules


def ignored_by_rules(rel, rules):
    """True when the file, or a parent folder of it, is ignored by these rules."""
    parts = rel.split("/")
    for i in range(1, len(parts) + 1):
        sub, is_dir, state = "/".join(parts[:i]), i < len(parts), None
        for neg, dir_only, rx in rules:
            if (not dir_only or is_dir) and rx.match(sub):
                state = not neg
        if state:
            return True
    return False


def is_git_ignored(root, rel):
    """Whether git would ignore this file, judged by the rules and not by whether the file is tracked."""
    if (root / ".git").exists() and which("git"):
        rc, _ = run_tool(["git", "check-ignore", "-q", "--no-index", "--", rel], root, 15)
        if rc in (0, 1):
            return rc == 0
    parts = rel.split("/")
    for i in range(len(parts)):  # .gitignore in the root and in each parent folder of the file
        d = "/".join(parts[:i])
        gi = root / d / ".gitignore" if d else root / ".gitignore"
        if gi.is_file() and ignored_by_rules("/".join(parts[i:]), gitignore_rules(read(gi))):
            return True
    return False


def is_git_tracked(root, rel):
    if (root / ".git").exists() and which("git"):
        rc, out = run_tool(["git", "ls-files", "--", rel], root, 15)
        return rc == 0 and bool(out.strip())
    return False


BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".woff", ".woff2", ".map", ".min.js"}


def _not_text(name, suffix):
    return name in SKIP_NAMES or suffix.lower() in BINARY_SUFFIXES


def mask(v):
    return v[:4] + "*" * 6 if len(v) > 8 else "*" * len(v)


def _value_ok(val):
    return not (PLACEHOLDER.search(val) or TEMPLATE.search(val) or not (PLAIN_VALUE.fullmatch(val) or _symbol_secret(val)))


def _wide_finding(rel, line, i):
    """The 0.2.2 wider generic rule for one line, or None."""
    if rel.lower().endswith(DOC_SUFFIXES):
        return None
    m = WIDE_ASSIGNMENT.search(line)
    if not m or NOT_A_SECRET_NAME.search(line[m.start():m.start(1)]):
        return None
    val = m.group(1)
    if not (_value_ok(val) and _looks_random(val)):
        return None
    return {"rule": "generic-assignment", "severity": "medium", "file": rel, "line": i, "masked": mask(val), "confidence": "low"}


def _plain_findings(rel, line, i):
    """Findings of the provider-specific rules and the plain generic rule for one line."""
    out = []
    for rule, rx, sev in PATTERNS:
        m = rx.search(line)
        if not m:
            continue
        val = m.group(1) if m.groups() else m.group(0)
        if rule == "generic-assignment" and not _value_ok(val):
            continue
        out.append({"rule": rule, "severity": sev, "file": rel, "line": i, "masked": mask(val),
                    "confidence": "medium" if sev == "high" else "low"})
    return out


def _text_findings(rel, text, wide=True):
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if len(line) > 1000:
            continue
        hits = _plain_findings(rel, line, i)
        if wide and not hits:  # the wider rule only looks at lines the other rules left alone
            hits = [h for h in [_wide_finding(rel, line, i)] if h]
        out += hits
    return out


def _tree_findings(root, include_tests, skips):
    out = []
    for p, rel in walk(root, skips=skips):
        if _not_text(p.name, p.suffix) or (is_test(rel) and not include_tests):
            continue
        text = read(p)
        if "\x00" not in text[:2000]:
            out += _text_findings(rel, text)
    return out


def _env_findings(root):
    env_files = [rel for p, rel in walk(root) if p.name.startswith(".env") and not p.name.endswith((".example", ".sample", ".template"))]
    out = []
    for rel in env_files[:10]:
        tracked = is_git_tracked(root, rel)
        if tracked or not is_git_ignored(root, rel):
            out.append({"rule": "env-file-not-ignored", "severity": "high", "file": rel, "line": 0, "masked": "",
                        "confidence": "high", "note": "env file is tracked by git" if tracked else "env file present and no .gitignore rule covers it"})
    return out


def _history_findings(root, use_gitleaks, notes):
    """Findings from git history via gitleaks, or None when it was not run."""
    if not (use_gitleaks and (root / ".git").exists()):
        return None
    if not which("gitleaks"):
        notes.append("git history not scanned: gitleaks not installed (optional)")
        return None
    rc, o = run_tool(["gitleaks", "detect", "--no-banner", "-r", "-", "-f", "json", "--redact"], root, 300)
    if rc is None:
        notes.append(tool_failure_note("gitleaks", o, 300) + "; git history was not scanned")
        return None
    if rc not in (0, 1):  # 0 = no leaks, 1 = leaks found; anything else is a failure, not a clean history
        notes.append(f"gitleaks failed (exit code {rc}); git history was not scanned")
        return None
    try:
        if o.strip():
            data = json.loads(o)
        elif rc == 0:
            data = []  # gitleaks prints nothing when it finds nothing
        else:
            raise ValueError("no output although leaks were reported")
        if not isinstance(data, list):
            raise ValueError("unexpected output shape")
        return [{"rule": x.get("RuleID"), "file": x.get("File"), "line": x.get("StartLine"), "commit": (x.get("Commit") or "")[:8]}
                for x in data if isinstance(x, dict)]
    except (ValueError, AttributeError):
        notes.append(f"gitleaks output could not be parsed (exit code {rc}); git history was not scanned")
        return None


def scan(root, include_tests=False, limit=100, use_gitleaks=True):
    notes = []
    skips = Skips()
    findings = _tree_findings(root, include_tests, skips)
    skips.large = [r for r in skips.large if not _not_text(r.rsplit("/", 1)[-1], Path(r).suffix)]  # a big image is not a missed secret
    notes += skips.notes()
    findings += _env_findings(root)
    history = _history_findings(root, use_gitleaks, notes)
    return {"tree_findings": len(findings), "findings": findings[:limit], "truncated": len(findings) > limit, "history_findings": history,
            "notes": notes,
            "caveat": "Raw scanners over-report: in the labelled study sample 93 of 120 hits were false positives. A real secret that was ever committed must be rotated.",
            "evidence": "Standard practice; Paper 1 found secret-like strings in about a quarter of latest trees in both arms."}
