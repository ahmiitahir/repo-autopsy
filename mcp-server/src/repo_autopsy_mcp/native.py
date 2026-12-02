"""Pure-Python measurements that need no external tools: line counts, test files,
Python cyclomatic complexity, and the internal import graph (Python and JS/TS).
These are the baseline and the fallback; scc, lizard and others refine them."""
import ast
import json
import os
import re
import statistics
from pathlib import Path

from .common import EXCLUDE_DIRS, LANG_EXT, read

TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "e2e", "cypress"}
TEST_NAME = re.compile(
    r"(^tests?\.py$)|(^test_.*\.py$)|(_test\.py$)"
    r"|(^test([-_.].*)?\.[jt]sx?$)|(\.(test|spec)(-d)?\.[jt]sx?$)", re.I)
JS_IMPORT = re.compile(
    r"""(?:from\s+|import\s*\(\s*|require\s*\(\s*|import\s+)['"]([^'"]+)['"]""")
JS_EXTS = [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"]


def walk_files(root):
    root = Path(root)
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in EXCLUDE_DIRS]
        for f in fn:
            p = Path(dp) / f
            yield p, p.relative_to(root).as_posix()


def is_test(rel):
    parts = [p.lower() for p in rel.split("/")]
    return any(p in TEST_DIRS for p in parts[:-1]) or bool(TEST_NAME.search(parts[-1]))


def count_lines(text, lang):
    n = 0
    in_block = False
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if lang == "python":
            if s.startswith("#"):
                continue
        else:
            if in_block:
                if "*/" in s:
                    in_block = False
                continue
            if s.startswith("/*"):
                if "*/" not in s:
                    in_block = True
                continue
            if s.startswith("//"):
                continue
        n += 1
    return n


def _is_default_case(case):
    p = case.pattern
    return case.guard is None and isinstance(p, ast.MatchAs) and p.pattern is None


def func_complexity(fn):
    """McCabe-style: 1 + decision points, not descending into nested functions. A match statement counts one per case,
    except an unguarded catch-all case (case _ or case name), which is the default branch and not a decision."""
    c = 1
    stack = list(ast.iter_child_nodes(fn))
    match_case = getattr(ast, "match_case", None)
    while stack:
        n = stack.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(n, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp)):
            c += 1
        elif match_case is not None and isinstance(n, match_case):
            c += 0 if _is_default_case(n) else 1
        elif isinstance(n, ast.BoolOp):
            c += len(n.values) - 1
        elif isinstance(n, ast.comprehension):
            c += 1 + len(n.ifs)
        stack.extend(ast.iter_child_nodes(n))
    return c


def _tarjan(nodes, adj):
    index, low, on, stack, res, i = {}, {}, set(), [], [], 0
    for v in nodes:
        if v in index:
            continue
        index[v] = low[v] = i
        i += 1
        stack.append(v)
        on.add(v)
        work = [(v, iter(adj.get(v, ())))]
        while work:
            node, it = work[-1]
            advanced = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = i
                    i += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(adj.get(w, ()))))
                    advanced = True
                    break
                elif w in on:
                    low[node] = min(low[node], index[w])
            if advanced:
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == node:
                        break
                res.append(comp)
    return res


def _py_modules(files):
    mods = {}
    for rel in files:
        if not rel.endswith(".py"):
            continue
        parts = rel[:-3].split("/")
        if parts[-1] == "__init__":
            parts = parts[:-1]
        if parts:
            mods[".".join(parts)] = rel
            if parts[0] == "src" and len(parts) > 1:
                mods[".".join(parts[1:])] = rel
    return mods


def _imported_names(node, pkg):
    """Dotted module names an import statement may refer to (relative imports resolved against the file's package)."""
    if isinstance(node, ast.Import):
        return [a.name for a in node.names]
    if not isinstance(node, ast.ImportFrom):
        return []
    base = node.module or ""
    if node.level:
        up = pkg[: len(pkg) - (node.level - 1)] if node.level > 1 else pkg
        base = ".".join(up + ([base] if base else []))
    return [base] + [f"{base}.{a.name}" if base else a.name for a in node.names]


def _internal_module(name, mods):
    """The project file for a dotted name: the longest internal prefix wins."""
    parts = name.split(".")
    for k in range(len(parts), 0, -1):
        cand = ".".join(parts[:k])
        if cand in mods:
            return mods[cand]
    return None


def _py_edges(root, rel, mods):
    try:
        tree = ast.parse(read(Path(root) / rel))
    except (SyntaxError, ValueError, RecursionError):
        return set()
    pkg = rel[:-3].split("/")[:-1]
    targets = {_internal_module(name, mods) for n in ast.walk(tree) for name in _imported_names(n, pkg)}
    return {t for t in targets if t and t != rel}


def _js_resolve(rel, spec, fileset):
    if spec.startswith("."):
        base = os.path.normpath(os.path.join(os.path.dirname(rel), spec)).replace("\\", "/")
        bases = [base]
    elif spec.startswith("@/") or spec.startswith("~/"):  # common Next.js / Vite alias
        tail = spec[2:]
        bases = [f"src/{tail}", tail]
    else:
        return None
    for b in bases:
        if b in fileset:
            return b
        for ext in JS_EXTS:
            if b + ext in fileset:
                return b + ext
        for ext in JS_EXTS:
            if f"{b}/index{ext}" in fileset:
                return f"{b}/index{ext}"
    return None


def _adjacency(root, rels_langs):
    rels = [r for r, _ in rels_langs]
    fileset = set(rels)
    mods = _py_modules(rels)
    adj = {r: set() for r in rels}
    for rel, lang in rels_langs:
        if lang == "python":
            adj[rel] |= _py_edges(root, rel, mods)
            continue
        for spec in JS_IMPORT.findall(read(Path(root) / rel)):
            tgt = _js_resolve(rel, spec, fileset)
            if tgt and tgt != rel:
                adj[rel].add(tgt)
    return adj


def _graph_metrics(rels, adj, edges):
    fan_out = {r: len(adj[r]) for r in rels}
    fan_in = {r: 0 for r in rels}
    for _, b in edges:
        fan_in[b] += 1
    comps = [c for c in _tarjan(rels, adj) if len(c) > 1]
    inst = [fan_out[r] / (fan_in[r] + fan_out[r]) for r in rels if fan_in[r] + fan_out[r] > 0]
    return {
        "nodes": len(rels),
        "edges": len(edges),
        "cycles": len(comps),
        "files_in_cycles": sum(len(c) for c in comps),
        "largest_cycle": max((len(c) for c in comps), default=0),
        "max_fan_in": max(fan_in.values(), default=0),
        "max_fan_out": max(fan_out.values(), default=0),
        "mean_instability": round(statistics.mean(inst), 4) if inst else None,
    }


def build_graph(root, rels_langs):
    adj = _adjacency(root, rels_langs)
    edges = [(a, b) for a, bs in adj.items() for b in bs]
    return _graph_metrics([r for r, _ in rels_langs], adj, edges), edges


def _update_config_flags(flags, p, rel):
    low, name = rel.lower(), p.name.lower()
    if low.startswith(".github/workflows/") and low.endswith((".yml", ".yaml")):
        flags["ci_workflow"] = True
    if name == "package.json" and rel.count("/") == 0:
        flags["package_json"] = True
    if name in ("pytest.ini", "conftest.py", "tox.ini") or (name == "pyproject.toml" and "pytest" in read(p)):
        flags["pytest_cfg"] = True
    if re.match(r"(jest|vitest)\.config\.", name):
        flags["jest_or_vitest_cfg"] = True


def _py_complexities(text):
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return []
    return [func_complexity(n) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def _complexity_summary(ccs):
    return {
        "py_functions": len(ccs),
        "py_cc_median": statistics.median(ccs) if ccs else None,
        "py_cc_p90": sorted(ccs)[int(0.9 * (len(ccs) - 1))] if ccs else None,
        "py_share_cc_gt10": round(sum(c > 10 for c in ccs) / len(ccs), 4) if ccs else None,
    }


def analyze(root):
    root = Path(root)
    loc = {"python": 0, "javascript": 0, "typescript": 0}
    test_loc = 0
    src_files, test_files = 0, 0
    config_flags = {"ci_workflow": False, "package_json": False, "pytest_cfg": False, "jest_or_vitest_cfg": False}
    ccs = []
    rels_langs = []
    for p, rel in walk_files(root):
        _update_config_flags(config_flags, p, rel)
        lang = LANG_EXT.get(p.suffix.lower())
        if not lang or p.name.lower().endswith(".d.ts"):
            continue
        text = read(p)
        n = count_lines(text, lang)
        if is_test(rel):
            test_loc += n
            test_files += 1
            continue
        loc[lang] += n
        src_files += 1
        rels_langs.append((rel, lang))
        if lang == "python":
            ccs += _py_complexities(text)
    src_loc = sum(loc.values())
    out = {
        "primary_language": max(loc, key=loc.get) if src_loc else None,
        "source_loc": src_loc,
        "loc_by_language": loc,
        "source_files": src_files,
        "test_files": test_files,
        "test_loc": test_loc,
        "test_to_source_ratio": round(test_loc / src_loc, 4) if src_loc else None,
        **config_flags,
        **_complexity_summary(ccs),
    }
    gm, edges = build_graph(root, rels_langs)
    out["graph"] = gm
    return out, edges


if __name__ == "__main__":
    import sys
    res, _ = analyze(sys.argv[1])
    print(json.dumps(res, indent=2))
