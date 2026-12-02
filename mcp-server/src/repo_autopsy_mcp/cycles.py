"""Import graph, cycles and instability for Python and JS/TS (standard library only)."""
from collections import defaultdict

from .native import analyze


def scan(root, top=20):
    res, edges = analyze(root)
    g = res["graph"]
    from .native import _tarjan  # same algorithm used in the studies
    rels = sorted({a for a, _ in edges} | {b for _, b in edges})
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
    comps = sorted((sorted(c) for c in _tarjan(rels, adj) if len(c) > 1), key=len, reverse=True)
    nodes = max(g["nodes"], 1)
    return {
        "files": g["nodes"], "edges": g["edges"],
        "cycles": len(comps), "files_in_cycles": g["files_in_cycles"],
        "files_in_cycles_pct": round(100 * g["files_in_cycles"] / nodes, 2),
        "largest_cycle": g["largest_cycle"],
        "max_fan_in": g["max_fan_in"], "max_fan_out": g["max_fan_out"], "mean_instability": g["mean_instability"],
        "cycle_members": [c[:12] for c in comps[:top]],
        "notes": ["Imports only: dynamic imports, aliases other than @/ and ~/, and cross-language coupling are not seen."],
        "evidence": "Paper 1: files in import cycles Holm p<.001 and size-adjusted (human repos had more).",
    }
