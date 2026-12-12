"""Build the target list for the scanner recall study, mechanically.

Reads GitHub's global advisory database for the preregistered (ecosystem, CWE) pairs, keeps the
advisories that carry a fixing commit on GitHub, and writes targets.csv in a fixed order.
No advisory is chosen by hand: the order is the API's default (newest first) and the cap per pair
is fixed in PREREGISTRATION_scanner_recall.md. Run it once, commit targets.csv, then run run_recall.py.

    python fetch_targets.py                 # unauthenticated, 60 requests an hour
    GITHUB_TOKEN=... python fetch_targets.py

Needs network. Writes targets.csv and fetch_funnel.json next to itself.
"""
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

# Preregistered scope: the vulnerability classes the scanner's rules claim to cover.
CWE_RULES = {
    918: ("SSRF", ["ssrf-dynamic-url", "dynamic-urllib"]),
    22: ("path traversal", ["path-join-user", "path-traversal"]),
    89: ("SQL injection", ["sql-string-built", "sql-raw-execute"]),
    94: ("code injection", ["eval-exec"]),
    95: ("eval injection", ["eval-exec"]),
    78: ("OS command injection", ["shell-true", "child-process"]),
    77: ("command injection", ["shell-true", "child-process"]),
    79: ("cross-site scripting", ["mark-safe", "html-injection", "jinja2-direct"]),
    502: ("unsafe deserialization", ["pickle-load"]),
    327: ("broken crypto", ["weak-hash"]),
    328: ("weak hash", ["weak-hash"]),
    295: ("improper certificate validation", ["tls-verify-off"]),
}
ECOSYSTEMS = ["pip", "npm"]
PER_PAIR = 12          # cap per (ecosystem, CWE), preregistered
PER_PAGE = 100
COMMIT_RE = re.compile(r"https://github\.com/([A-Za-z0-9_.\-]+)/([A-Za-z0-9_.\-]+)/commit/([0-9a-f]{40})")


def get(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "repo-autopsy-recall-study",
        "X-GitHub-Api-Version": "2022-11-28"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) and attempt < 3:
                wait = 60 * (attempt + 1)
                print("  rate limited, waiting %ds" % wait, file=sys.stderr)
                time.sleep(wait)
                continue
            raise
        except Exception as e:          # IncompleteRead, connection reset, timeout
            if attempt < 3:
                print("  %s, retrying" % type(e).__name__, file=sys.stderr)
                time.sleep(5 * (attempt + 1))
                continue
            raise
    return []


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma-separated eco:cwe pairs to fetch, e.g. pip:22,npm:89. Merges into targets.csv.")
    cli = ap.parse_args()
    want = {tuple(x.split(":")) for x in cli.only.split(",") if x} or None
    rows, funnel = [], {"pairs": 0, "advisories_seen": 0, "reviewed": 0, "with_fix_commit": 0, "kept": 0, "dropped_duplicate": 0}
    seen = set()
    existing = []
    if want and os.path.exists("targets.csv"):
        existing = list(csv.DictReader(open("targets.csv")))
        seen.update((r["owner"].lower(), r["repo"].lower(), r["fix_commit"]) for r in existing)
        print("merging into %d existing targets" % len(existing))
    for eco in ECOSYSTEMS:
        for cwe, (label, _) in sorted(CWE_RULES.items()):
            if want and (eco, str(cwe)) not in want:
                continue
            funnel["pairs"] += 1
            url = "https://api.github.com/advisories?ecosystem=%s&cwes=%d&per_page=%d&sort=published&direction=desc" % (eco, cwe, PER_PAGE)
            try:
                advisories = get(url)
            except Exception as e:
                print("  %s cwe-%d: fetch failed (%s)" % (eco, cwe, e), file=sys.stderr)
                continue
            kept_here = 0
            for a in advisories:
                funnel["advisories_seen"] += 1
                if a.get("withdrawn_at"):
                    continue
                if not a.get("github_reviewed_at"):
                    continue
                funnel["reviewed"] += 1
                m = next((COMMIT_RE.match(r) for r in a.get("references") or [] if COMMIT_RE.match(r)), None)
                if not m:
                    continue
                funnel["with_fix_commit"] += 1
                owner, repo, sha = m.group(1), m.group(2), m.group(3)
                key = (owner.lower(), repo.lower(), sha)
                if key in seen:
                    funnel["dropped_duplicate"] += 1
                    continue
                if kept_here >= PER_PAIR:
                    continue
                seen.add(key)
                kept_here += 1
                funnel["kept"] += 1
                pkg = (a.get("vulnerabilities") or [{}])[0].get("package") or {}
                rows.append({"ghsa_id": a["ghsa_id"], "cve_id": a.get("cve_id") or "", "ecosystem": eco,
                             "cwe": cwe, "cwe_label": label, "severity": a.get("severity") or "",
                             "package": pkg.get("name") or "", "owner": owner, "repo": repo,
                             "fix_commit": sha, "clone_url": "https://github.com/%s/%s.git" % (owner, repo),
                             "summary": (a.get("summary") or "").replace("\n", " ")[:160],
                             "advisory_url": a.get("html_url") or ""})
            print("%s cwe-%-3d %-34s kept %d" % (eco, cwe, label, kept_here))

    rows = existing + rows
    rows.sort(key=lambda r: (r["ecosystem"], int(r["cwe"]), r["ghsa_id"]))
    fields = list(rows[0].keys()) if rows else []
    with open("targets.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    if want and os.path.exists("fetch_funnel.json"):
        old = json.load(open("fetch_funnel.json"))
        funnel = {k: old.get(k, 0) + v for k, v in funnel.items()}
        funnel["topped_up"] = sorted(":".join(x) for x in want)
    json.dump(funnel, open("fetch_funnel.json", "w"), indent=1)
    print("\n%d targets -> targets.csv" % len(rows))
    print("funnel:", funnel)


if __name__ == "__main__":
    main()
