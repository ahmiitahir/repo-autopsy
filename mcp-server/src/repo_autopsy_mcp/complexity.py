"""Cyclomatic complexity per function. Python uses the standard library; JS/TS needs the optional 'lizard' package."""
import ast
import statistics

from .common import LANG_EXT, Skips, is_test, read, walk
from .native import func_complexity

LIMIT = 10


def _python_functions(p, rel):
    """(functions, note) for one Python file; the note is set when the file could not be parsed."""
    try:
        tree = ast.parse(read(p))
    except (SyntaxError, ValueError, RecursionError):
        return [], f"could not parse {rel}"
    return [{"file": rel, "function": n.name, "line": n.lineno, "complexity": func_complexity(n)}
            for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))], None


def _js_functions(js_files, notes):
    try:
        import lizard  # optional
    except ImportError:
        notes.append(f"{len(js_files)} JS/TS files skipped: install 'lizard' (pip install lizard) for JS/TS complexity")
        return []
    return [{"file": rel, "function": f.name, "line": f.start_line, "complexity": f.cyclomatic_complexity}
            for p, rel in js_files for f in lizard.analyze_file(str(p)).function_list]


def scan(root, limit=LIMIT, include_tests=False, top=30):
    if limit < 0:
        raise ValueError("limit must be 0 or more: functions with complexity above the limit are reported")
    funcs, notes, js_files = [], [], []
    skips = Skips()
    for p, rel in walk(root, set(LANG_EXT), skips=skips):
        if not include_tests and is_test(rel):
            continue
        if LANG_EXT[p.suffix.lower()] != "python":
            js_files.append((p, rel))
            continue
        found, note = _python_functions(p, rel)
        funcs += found
        if note:
            notes.append(note)
    if js_files:
        funcs += _js_functions(js_files, notes)
    notes += skips.notes()
    ccs = sorted(f["complexity"] for f in funcs)
    over = sorted((f for f in funcs if f["complexity"] > limit), key=lambda f: -f["complexity"])
    return {
        "limit": limit,
        "functions": len(funcs),
        "median": statistics.median(ccs) if ccs else None,
        "p90": ccs[int(0.9 * (len(ccs) - 1))] if ccs else None,
        "share_over_limit": round(len(over) / len(funcs), 4) if funcs else None,
        "over_limit_count": len(over),
        "worst": over[:top],
        "notes": notes,
        "evidence": "Paper 1: share of functions above 10 and P90 complexity higher in LLM-signal repos (Holm p<.001, size-adjusted). Limit of 10 is a convention.",
    }
