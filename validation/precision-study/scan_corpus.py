"""Scan a folder of projects and record every finding, at a chosen version of the server.

Used for the precision side of the measurements: how often the scanner speaks on code that was
not written for it. The recall side is in ../scanner-recall.

    python3 scan_corpus.py ~/corpora/third_party --out third_party_0.2.5.json
    python3 scan_corpus.py ~/corpora/third_party --version c15d99b --out third_party_0.2.3.json

--version checks that commit's `mcp-server/src/repo_autopsy_mcp` out of git into a temporary folder
and imports the scanner from there, so an older release can be re-measured on the same corpus
without touching the working tree. Without it the working tree's scanner is used.

Every project directly inside the corpus folder is scanned on its own. External tools (bandit,
semgrep) are off, so this measures the server's own rules only.
"""
import argparse
import collections
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SRC = "mcp-server/src/repo_autopsy_mcp"
EXT = (".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")


def load_scanner(version, repo_root):
    """Import repo_autopsy_mcp.security, from a git revision when one is named."""
    if not version:
        sys.path.insert(0, str(repo_root / "mcp-server" / "src"))
    else:
        tmp = Path(tempfile.mkdtemp(prefix="scanner_%s_" % version))
        pkg = tmp / "repo_autopsy_mcp"
        pkg.mkdir(parents=True)
        listing = subprocess.run(["git", "ls-tree", "--name-only", "%s:%s" % (version, SRC)],
                                 cwd=str(repo_root), capture_output=True, text=True, check=True)
        for name in listing.stdout.split():
            if not name.endswith(".py"):
                continue
            blob = subprocess.run(["git", "show", "%s:%s/%s" % (version, SRC, name)],
                                  cwd=str(repo_root), capture_output=True, text=True, check=True)
            (pkg / name).write_text(blob.stdout)
        sys.path.insert(0, str(tmp))
        print("scanner from %s -> %s" % (version, tmp))
    from repo_autopsy_mcp import security
    return security


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("corpus", help="folder whose immediate subfolders are the projects to scan")
    ap.add_argument("--out", default="corpus_scan.json")
    ap.add_argument("--version", default="", help="git revision of the server to measure, e.g. c15d99b")
    ap.add_argument("--repo-root", default=str(Path(__file__).resolve().parents[2]))
    args = ap.parse_args()

    repo_root = Path(args.repo_root)
    security = load_scanner(args.version, repo_root)
    corpus = Path(args.corpus).expanduser()
    out, totals = {}, collections.Counter()
    for d in sorted(p for p in corpus.iterdir() if p.is_dir()):
        t0 = time.time()
        srcs = [p for p in d.rglob("*") if p.suffix in EXT and "node_modules" not in p.parts and ".git" not in p.parts]
        lines = 0
        for p in srcs:
            try:
                lines += len(p.read_text(errors="replace").splitlines())
            except Exception:
                pass
        try:
            r = security.scan(d, use_external=False, limit=3000)
            out[d.name] = {"files": len(srcs), "lines": lines, "total": r["total"], "truncated": r.get("truncated"),
                           "notes": r.get("notes"), "secs": round(time.time() - t0, 1),
                           "findings": [{"rule": f["rule_id"], "sev": f["severity"], "file": f["file"],
                                         "line": f.get("line"), "msg": f["message"][:150]} for f in r["findings"]]}
            totals["lines"] += lines
            totals["findings"] += r["total"]
        except Exception as e:
            out[d.name] = {"files": len(srcs), "lines": lines, "error": "%s: %s" % (type(e).__name__, e),
                           "secs": round(time.time() - t0, 1)}
        json.dump(out, open(args.out, "w"), indent=1)
        print("%-24s files=%-5d lines=%-7d findings=%s  %ss" % (d.name, len(srcs), lines,
              out[d.name].get("total", out[d.name].get("error")), out[d.name]["secs"]))

    rules = collections.Counter(f["rule"] for v in out.values() for f in v.get("findings", []))
    sev = collections.Counter(f["sev"] for v in out.values() for f in v.get("findings", []))
    print("\n%d projects, %d source lines, %d findings (%.3f per KLOC)"
          % (len(out), totals["lines"], totals["findings"], 1000 * totals["findings"] / max(1, totals["lines"])))
    print("by rule:", dict(rules), "\nby severity:", dict(sev))
    print("-> %s" % args.out)


if __name__ == "__main__":
    main()
