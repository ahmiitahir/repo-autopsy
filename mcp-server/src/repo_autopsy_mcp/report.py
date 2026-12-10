"""Combined report. No composite score: each area gets a status and the evidence tier of its rule.
Each check runs on its own, so one that fails is reported as an error and the others still return."""
from . import complexity, cycles, deps, secrets_scan, security
from .native import analyze

PROJECT_KEYS = ("primary_language", "source_loc", "source_files", "test_files", "test_to_source_ratio", "ci_workflow")


def _guard(name, fn, errors):
    """Run one check. On any failure return None and say so in errors."""
    try:
        return fn()
    except Exception as e:  # a bug or a strange project in one checker must not hide the others
        errors.append(f"{name} check failed ({type(e).__name__}: {e}); it is missing from this report")
        return None


def _high_security(sec):
    return [f for f in (sec["findings"] if sec else []) if f["severity"] == "high" and f["evidence"] != "tool"]


def _secrets_status(sc):
    if any(f["severity"] == "high" for f in sc["findings"]):
        return "fix"
    return "review" if sc["findings"] else "ok"


def _security_status(sec, high):
    if high:
        return "review"
    if sec["total"]:
        return "review-low"
    if not sec.get("files_scanned") and sec.get("files_skipped"):
        return "not-checked"   # 0.2.4b: every candidate file was documentation, an example or minified, so nothing was examined
    return "ok"


def _deps_status(dp):
    if not dp["checked"]:
        return "not-checked"
    return "review" if dp.get("vulnerable_total") else "ok"


def _statuses(cx, cy, sec, sc, dp, meta):
    high = _high_security(sec)
    return {
        "complexity": "error" if cx is None else ("fix" if cx["over_limit_count"] else "ok"),
        "cycles": "error" if cy is None else ("fix" if cy["cycles"] else "ok"),
        "security": "error" if sec is None else _security_status(sec, high),
        "secrets": "error" if sc is None else _secrets_status(sc),
        "dependencies": "error" if dp is None else _deps_status(dp),
        "tests": "error" if meta is None else ("fix" if meta["test_files"] == 0 else "ok"),
    }


def _to_fix(cx, cy, sec, sc, meta):
    todo = []
    for f in (cx["worst"][:5] if cx else []):
        todo.append(f"Split {f['function']} ({f['file']}:{f['line']}), complexity {f['complexity']}")
    for c in (cy["cycle_members"][:3] if cy else []):
        todo.append("Break import cycle: " + " <-> ".join(c[:4]))
    for f in _high_security(sec)[:8]:
        todo.append(f"{f['rule']} at {f['file']}:{f['line']}: {f['fix']}")
    for f in (sc["findings"][:5] if sc else []):
        if f["severity"] == "high":
            todo.append(f"Check possible secret ({f['rule']}) at {f['file']}:{f['line']}; rotate if real")
    if meta is not None and meta["test_files"] == 0:
        todo.append("Add tests; the project has none")
    return todo


def _pick(res, keys):
    return None if res is None else {k: res.get(k) for k in keys}


def run(root, offline=None, use_external=True):
    errors = []
    cx = _guard("complexity", lambda: complexity.scan(root), errors)
    cy = _guard("cycles", lambda: cycles.scan(root), errors)
    sec = _guard("security", lambda: security.scan(root, use_external=use_external, offline=offline), errors)
    sc = _guard("secrets", lambda: secrets_scan.scan(root, use_gitleaks=use_external), errors)
    dp = _guard("dependencies", lambda: deps.scan(root, offline=offline), errors)
    meta = _guard("project metrics", lambda: analyze(root)[0], errors)
    notes = errors + [n for r in (cx, sec, sc, dp) if r for n in r["notes"]]
    return {"status": _statuses(cx, cy, sec, sc, dp, meta), "to_fix_first": _to_fix(cx, cy, sec, sc, meta),
            "project": _pick(meta, PROJECT_KEYS),
            "complexity": _pick(cx, ("functions", "median", "p90", "share_over_limit", "over_limit_count")),
            "cycles": _pick(cy, ("files", "edges", "cycles", "files_in_cycles_pct")),
            "security": None if sec is None else {"total": sec["total"], "by_rule": sec["by_rule"]},
            "secrets": None if sc is None else {"tree_findings": sc["tree_findings"]},
            "dependencies": _pick(dp, ("packages", "checked", "vulnerable_total")),
            "notes": list(dict.fromkeys(notes)),
            "caveat": "Signals from static checks, not proof of correctness or security."}
