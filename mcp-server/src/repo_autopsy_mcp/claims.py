"""Verify an LLM's architecture claims against the code (Paper 2 method)."""
import json
from collections import defaultdict
from pathlib import Path

from .common import LANG_EXT, is_test, walk
from .native import analyze

CONTAINERS = {"src", "app", "lib", "packages", "server", "client", "backend", "frontend", "apps"}


def unit_of(rel):
    parts = rel.split("/")
    if len(parts) == 1:
        return "."
    if parts[0] in CONTAINERS and len(parts) > 2:
        return f"{parts[0]}/{parts[1]}"
    return parts[0]


def _norm(p, root=None):
    """Posix path relative to the project root. Keeps dot-folders such as .github and .env, accepts backslashes,
    a leading ./ and an absolute path inside the project."""
    s = str(p).strip().replace("\\", "/")
    if root is not None:
        r = root.as_posix().rstrip("/") + "/"
        if s.startswith(r):
            s = s[len(r):]
    while s.startswith("./"):
        s = s[2:]
    s = s.strip("/")
    return "" if s == "." else s


def _paths(value, where):
    """A list of path strings. A single string is accepted as a one-item list."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple)) and all(isinstance(x, str) for x in value):
        return list(value)
    raise ValueError(f"{where} must be a list of path strings")


def _list_of_objects(value, where):
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(x, dict) for x in value):
        raise ValueError(f"{where} must be a list of objects")
    return [dict(x) for x in value]


def build_claims(claims_json=None, cited_paths=None, components=None, dependencies=None):
    """The claims object from a JSON string or object, from plain arguments, or from both (lists are joined). The inputs are not changed."""
    if claims_json is None and cited_paths is None and components is None and dependencies is None:
        raise ValueError("nothing to check: pass cited_paths, components or dependencies (or claims_json)")
    base = {}
    if isinstance(claims_json, str):
        try:
            base = json.loads(claims_json)
        except json.JSONDecodeError as e:
            raise ValueError(f"claims_json is not valid JSON ({e.msg} at position {e.pos})") from e
    elif claims_json is not None:
        base = claims_json
    if not isinstance(base, dict):
        raise ValueError('claims_json must be a JSON object such as {"components": [], "dependencies": [], "cited_paths": []}')
    return {
        "cited_paths": _paths(base.get("cited_paths"), "cited_paths") + _paths(cited_paths, "cited_paths"),
        "components": _list_of_objects(base.get("components"), "components") + _list_of_objects(components, "components"),
        "dependencies": _list_of_objects(base.get("dependencies"), "dependencies") + _list_of_objects(dependencies, "dependencies"),
    }


def _clean(claims):
    """Validate the shape of the claims object and return (cited_paths, components, dependencies)."""
    if not isinstance(claims, dict):
        raise ValueError('claims must be a JSON object such as {"components": [], "dependencies": [], "cited_paths": []}')
    cited = _paths(claims.get("cited_paths"), "cited_paths")
    comps = _list_of_objects(claims.get("components"), "components")
    deps = _list_of_objects(claims.get("dependencies"), "dependencies")
    for i, c in enumerate(comps):
        c["paths"] = _paths(c.get("paths"), f"components[{i}].paths")
        cited += c["paths"]
    for i, d in enumerate(deps):
        d["evidence_paths"] = _paths(d.get("evidence_paths"), f"dependencies[{i}].evidence_paths")
        cited += d["evidence_paths"]
        for k in ("from", "to"):
            if d.get(k) is not None and not isinstance(d[k], str):
                raise ValueError(f"dependencies[{i}].{k} must be a string")
    return cited, comps, deps


def _exists(p, files, dirs, root):
    """In the walked tree, or on disk inside the project (dot-folders and build output are skipped by the walk but exist)."""
    if not p:
        return False
    if p in files or p in dirs:
        return True
    if ".." in p.split("/"):
        return False
    try:
        full = root / p
        return full.exists() and full.resolve().is_relative_to(root.resolve())
    except (OSError, ValueError):
        return False


class _Tree:
    """The project's files and folders, and how a claim's path or name maps to a directory unit."""

    def __init__(self, root):
        self.root = Path(root)
        self.files = {rel for _, rel in walk(self.root)}
        self.dirs = {"/".join(f.split("/")[:i]) for f in self.files for i in range(1, len(f.split("/")))}

    def exists(self, p):
        return _exists(p, self.files, self.dirs, self.root)

    def unit(self, pth):  # a directory endpoint is its own unit; a file endpoint maps to its containing unit
        return unit_of(pth + "/_") if pth in self.dirs else unit_of(pth)

    def norm(self, p):
        return _norm(p, self.root)


def _component_units(comps, tree):
    out = {}
    for c in comps:
        for pth in c["paths"]:
            out[tree.norm(pth)] = c.get("name")
    return out


def _coverage(comps, src, tree):
    covered = set()
    for c in comps:
        for pth in c["paths"]:
            pth = tree.norm(pth)
            covered |= {s for s in src if s == pth or s.startswith(pth + "/")}
    return round(len(covered) / len(src), 3) if src else None


def _endpoint_unit(x, comp_units, tree):
    """A dependency endpoint is a component name or a path in the project; anything else is None."""
    for pth, name in comp_units.items():
        if x == name:
            return tree.unit(pth)
    n = tree.norm(x)
    return tree.unit(n) if tree.exists(n) else None


def _resolve_dependencies(deps, comp_units, tree):
    """(edges between known units, claimed edges with an unknown endpoint, the unknown endpoint names)."""
    resolved, unresolved, unknown = set(), set(), set()
    for d in deps:
        if not (d.get("from") and d.get("to")) or d["from"] == d["to"]:
            continue
        a_u, b_u = _endpoint_unit(d["from"], comp_units, tree), _endpoint_unit(d["to"], comp_units, tree)
        if a_u is None or b_u is None:
            unresolved.add((d["from"], d["to"]))
            unknown |= {x for x, u in ((d["from"], a_u), (d["to"], b_u)) if u is None}
        elif a_u != b_u:
            resolved.add((a_u, b_u))
    return resolved, unresolved, unknown


def _scores(tp, claimed_n, ref_n):
    prec = round(tp / claimed_n, 3) if claimed_n else None
    rec = round(tp / ref_n, 3) if ref_n else None
    f1 = round(2 * prec * rec / (prec + rec), 3) if prec and rec else (0.0 if prec == 0 or rec == 0 else None)
    return prec, rec, f1


def _dependency_result(deps, comp_units, tree, ref):
    resolved, unresolved, unknown = _resolve_dependencies(deps, comp_units, tree)
    claimed_n = len(resolved) + len(unresolved)
    prec, rec, f1 = _scores(len(resolved & ref), claimed_n, len(ref))
    result = {"claimed_edges": claimed_n, "reference_edges": len(ref), "precision": prec, "recall": rec, "f1": f1,
              "unsupported_edges": (sorted(resolved - ref) + sorted(unresolved))[:30], "unclaimed_reference_edges": sorted(ref - resolved)[:30],
              "unresolved_endpoints": sorted(unknown)}
    return result, unknown


def verify(root, claims):
    """claims: {"components":[{"name","paths":[..]}], "dependencies":[{"from","to","evidence_paths":[..]}], "cited_paths":[..]}"""
    tree = _Tree(root)
    cited, comps, deps = _clean(claims)
    cited = [n for n in (tree.norm(c) for c in cited) if n]
    missing = sorted({c for c in cited if not tree.exists(c)})
    _, edges = analyze(tree.root)
    src = [rel for _, rel in walk(tree.root, set(LANG_EXT)) if not is_test(rel)]
    ref = {(unit_of(a), unit_of(b)) for a, b in edges if unit_of(a) != unit_of(b)}
    dependency, unknown = _dependency_result(deps, _component_units(comps, tree), tree, ref)
    notes = ["Reference is the import graph aggregated to directory units; configuration, runtime and cross-language coupling are not in it, so precision is a lower bound."]
    if unknown:
        notes.append(f"{len(unknown)} dependency endpoint(s) match no component name or existing path and are counted as unsupported claims: " + ", ".join(sorted(unknown)[:10]))
    return {
        "cited_paths": len(cited), "missing_paths": missing[:50], "missing_path_rate": round(len(missing) / len(set(cited)), 3) if cited else None,
        "component_file_coverage": _coverage(comps, src, tree),
        "dependency": dependency,
        "notes": notes,
        "evidence": "Paper 2: dependency precision 0.43 to 0.51 and 1.9% to 3.7% missing paths in LLM reports; accuracy did not improve with prompt detail.",
    }
