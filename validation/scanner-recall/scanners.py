"""Scanner adapters for the recall harness.

Every adapter returns the same shape, so the scoring in run_recall.py does not care which scanner
produced a finding:

    {"file": "app/views.py",   # repo-relative, forward slashes, as git reports paths
     "line": 42,               # 1-based; 0 when the scanner reports no line
     "rule": "python.lang.security.audit.eval-detected",
     "cwes": {94, 95}}         # CWE numbers the rule itself declares, empty when it declares none

"cwes" is how a comparator's findings are matched to a target's CWE class. We do not hand-pick which
of a comparator's rules count for which CWE: the mapping comes from the vendor's own rule metadata.
Our scanner has no such metadata, so for it the mapping is the preregistered CLASS_RULES table
inverted. That asymmetry is stated in Addendum 2 and is why the mapping-free metric (any_line_hit)
is the primary comparison.

Adapters return (findings, meta). meta carries the version string and the exact command, so every
row in the results can be traced to a scanner build.
"""
import json
import re
import subprocess
from pathlib import Path

CWE_NUM = re.compile(r"CWE[-\s]?(\d{1,4})")


def _rel(path, root):
    """Scanner output -> repo-relative posix path, matching how git names files."""
    p = str(path).replace("\\", "/")
    if p.startswith("./"):
        p = p[2:]
    if p.startswith("/") or (len(p) > 1 and p[1] == ":"):
        try:
            p = Path(p).resolve().relative_to(Path(root).resolve()).as_posix()
        except Exception:
            return p.lstrip("/")
    return p


def _cwes(blob):
    """Pull CWE numbers out of whatever shape the scanner put them in."""
    out = set()
    if blob is None:
        return out
    if isinstance(blob, dict):
        blob = [blob.get("id", blob)]
    if isinstance(blob, (str, int)):
        blob = [blob]
    for item in blob:
        if isinstance(item, int):
            out.add(item)
        elif isinstance(item, dict):
            out |= _cwes(item.get("id"))
        elif isinstance(item, str):
            out |= {int(m) for m in CWE_NUM.findall(item)}
    return out


# --- repo-autopsy -------------------------------------------------------------------------------

def run_repo_autopsy(root, class_rules, limit=3000, timeout=None):
    from repo_autopsy_mcp import security
    rule_cwes = {}
    for cwe, rules in class_rules.items():
        for r in rules:
            rule_cwes.setdefault(r, set()).add(cwe)
    r = security.scan(root, use_external=False, limit=limit)
    findings = [{"file": _rel(f["file"], root), "line": f.get("line") or 0,
                 "rule": f["rule"], "cwes": rule_cwes.get(f["rule"], set())}
                for f in r["findings"]]
    try:
        from repo_autopsy_mcp import __version__ as ver
    except Exception:
        ver = "unknown"
    return findings, {"version": "repo-autopsy-mcp " + str(ver), "command": "security.scan(use_external=False)"}


# --- semgrep ------------------------------------------------------------------------------------

SEMGREP_CONFIG = "p/security-audit"      # pinned in Addendum 2; registry pack, cached under ~/.semgrep


def run_semgrep(root, class_rules=None, limit=None, timeout=900, config=SEMGREP_CONFIG, extra_args=()):
    cmd = ["semgrep", "scan", "--json", "--quiet", "--metrics=off", "--disable-version-check",
           "--no-git-ignore", "--timeout", "30", "--config", config, *extra_args, "."]
    p = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, timeout=timeout)
    if not p.stdout.strip():
        raise RuntimeError("semgrep produced no output: " + (p.stderr or "")[-300:])
    data = json.loads(p.stdout)
    findings = []
    for r in data.get("results", []):
        extra = r.get("extra") or {}
        meta = extra.get("metadata") or {}
        findings.append({"file": _rel(r.get("path", ""), root),
                         "line": int((r.get("start") or {}).get("line") or 0),
                         "rule": r.get("check_id", ""),
                         "cwes": _cwes(meta.get("cwe"))})
    return findings, {"version": _tool_version(["semgrep", "--version"]), "command": " ".join(cmd)}


# --- bandit (python only; a second opinion, not a headline comparator) ----------------------------

def run_bandit(root, class_rules=None, limit=None, timeout=900):
    cmd = ["bandit", "-r", ".", "-f", "json", "-q"]
    p = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, timeout=timeout)
    if not p.stdout.strip():
        raise RuntimeError("bandit produced no output: " + (p.stderr or "")[-300:])
    data = json.loads(p.stdout)
    findings = []
    for r in data.get("results", []):
        findings.append({"file": _rel(r.get("filename", ""), root),
                         "line": int(r.get("line_number") or 0),
                         "rule": r.get("test_id", ""),
                         "cwes": _cwes(r.get("issue_cwe"))})
    return findings, {"version": _tool_version(["bandit", "--version"]), "command": " ".join(cmd)}


def _tool_version(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[0][:80]
    except Exception:
        return "unknown"


SCANNERS = {"repo-autopsy": run_repo_autopsy, "semgrep": run_semgrep, "bandit": run_bandit}
PYTHON_ONLY = {"bandit"}
