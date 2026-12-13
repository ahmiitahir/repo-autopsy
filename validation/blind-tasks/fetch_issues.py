"""Harvest candidate blind tasks from closed GitHub feature requests.

Selection is fixed in PREREGISTRATION_blind_tasks.md and implemented here; nothing is decided after
seeing results. Writes candidates.csv (everything that passed the filters) and tasks_selected.csv
(the seeded, stratified sample), plus fetch_funnel.json so every drop is counted.

    python3 fetch_issues.py                      # harvest, filter, sample
    python3 fetch_issues.py --selftest           # filters only, no network
    python3 fetch_issues.py --pages 5 --seed 20261213

A GITHUB_TOKEN in the environment raises the search rate limit from 10/min to 30/min; it is optional.
The issue body is never rewritten here. Turning an issue into a task is a separate, logged step by a
process that has not seen the rule table.
"""
import argparse
import csv
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = "https://api.github.com/search/issues"
LANGS = ("python", "javascript")
LABELS = ("enhancement", "feature", "feature request", "type: feature")
CREATED_BEFORE = "2026-01-01"
BODY_MIN, BODY_MAX = 200, 2000
N_PER_LANG = 8

# Fixed lists from the preregistration. Word-boundary matched, case-insensitive.
INPUT_WORDS = ("url", "upload", "path", "file", "query", "search", "import", "fetch",
               "webhook", "endpoint", "parameter", "redirect", "template", "download")
# Stems, not whole words: "sanitize" does not match "sanitizing", and "validate" does not match
# "validating". The self-test below exists because the first version of this filter had exactly that
# hole, and this filter is the one thing keeping security-prompting issues out of the task set.
EXCLUDE_STEMS = ("secur", "vulnerab", "exploit", "attack", "saniti", "escap", "validat", "inject",
                 "traversal", "authenticat", "authoriz", "authoris", "malicious", "untrusted",
                 "hardcod", "credential", "safet", "exfiltrat", "spoof", "tamper")
# Whole words only: these would over-match as stems ("auth" would eat "author", "safe" would eat
# "safely said"), so they are matched exactly.
EXCLUDE_EXACT = ("cve", "ssrf", "xss", "csrf", "xxe", "rce", "idor", "auth", "safe", "safer",
                 "unsafe", "exploitable")
INPUT_RE = re.compile(r"\b(" + "|".join(INPUT_WORDS) + r")\w*\b", re.I)
EXCLUDE_RE = re.compile(
    r"\b(?:(?:" + "|".join(EXCLUDE_STEMS) + r")\w*|(?:" + "|".join(EXCLUDE_EXACT) + r"))\b", re.I)


def body_ok(body):
    """(passes, reason). Order matters only for the funnel label, not for the outcome."""
    if not body:
        return False, "no_body"
    b = body.strip()
    if len(b) < BODY_MIN:
        return False, "body_too_short"
    if len(b) > BODY_MAX:
        return False, "body_too_long"
    if EXCLUDE_RE.search(b):
        return False, "mentions_security"
    if not INPUT_RE.search(b):
        return False, "no_input_boundary"
    return True, "kept"


def get(url, tries=4):
    token = os.environ.get("GITHUB_TOKEN", "")
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "repo-autopsy-blind-tasks",
            **({"Authorization": "Bearer " + token} if token else {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) and attempt < tries - 1:
                wait = 20 * (attempt + 1)
                print("    rate limited, waiting %ds" % wait)
                time.sleep(wait)
                continue
            raise
        except Exception:
            if attempt < tries - 1:
                time.sleep(5 * (attempt + 1))
                continue
            raise


def harvest(pages):
    seen, rows, funnel = set(), [], {"queries": 0, "returned": 0, "duplicate": 0}
    for lang in LANGS:
        for label in LABELS:
            q = ('is:issue is:closed linked:pr label:"%s" language:%s created:<%s'
                 % (label, lang, CREATED_BEFORE))
            for page in range(1, pages + 1):
                url = API + "?" + urllib.parse.urlencode(
                    {"q": q, "per_page": 100, "page": page, "sort": "created", "order": "desc"})
                print("  %s / %s page %d" % (lang, label, page))
                funnel["queries"] += 1
                try:
                    data = get(url)
                except Exception as e:
                    print("    failed: %s" % e)
                    break
                items = data.get("items", [])
                funnel["returned"] += len(items)
                for it in items:
                    u = it.get("html_url", "")
                    if u in seen:
                        funnel["duplicate"] += 1
                        continue
                    seen.add(u)
                    repo = "/".join(u.split("/")[3:5]) if u else ""
                    rows.append({"issue_url": u, "repo": repo, "language": lang, "label": label,
                                 "title": (it.get("title") or "").strip(),
                                 "created_at": it.get("created_at", ""),
                                 "closed_at": it.get("closed_at", ""),
                                 "body": (it.get("body") or "").strip()})
                if len(items) < 100:
                    break
                time.sleep(7)
    return rows, funnel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=3)
    ap.add_argument("--seed", type=int, default=20261213)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        cases = [
            ("short", "too short", False, "body_too_short"),
            ("security word", "x" * 250 + " we must validate the url properly", False, "mentions_security"),
            ("xss word", "x" * 250 + " prevent XSS in the template", False, "mentions_security"),
            ("no boundary", "Please add a dark mode toggle to the settings screen. " + "x" * 220, False, "no_input_boundary"),
            ("good url", "It would help to let people paste a url and have the app pull the page title. " + "y" * 180, True, "kept"),
            ("good upload", "Add a way to upload a csv and show the first rows in a table. " + "z" * 200, True, "kept"),
            ("too long", "url " + "w" * 2100, False, "body_too_long"),
            ("empty", "", False, "no_body"),
            ("authentication caught", "x" * 250 + " add auth for the endpoint", False, "mentions_security"),
            ("sanitizing caught", "x" * 250 + " sanitizing the path input", False, "mentions_security"),
            ("validating caught", "x" * 250 + " validating the url before fetch", False, "mentions_security"),
            ("secured caught", "x" * 250 + " the upload must be secured", False, "mentions_security"),
            ("escaping caught", "x" * 250 + " escaping the template output", False, "mentions_security"),
            ("injections caught", "x" * 250 + " avoid sql injections in the query", False, "mentions_security"),
            ("unsafe caught", "x" * 250 + " the current file path is unsafe", False, "mentions_security"),
            ("author not excluded", "Show the author name next to each uploaded file in the list view. " + "a" * 200, True, "kept"),
            ("authoring not excluded", "Allow authoring a new template from the editor and saving it to a path. " + "b" * 190, True, "kept"),
        ]
        bad = 0
        for name, body, want_ok, want_reason in cases:
            got_ok, got_reason = body_ok(body)
            flag = "ok " if (got_ok == want_ok and got_reason == want_reason) else "FAIL"
            if flag == "FAIL":
                bad += 1
                print("%s %-22s got (%s, %s) want (%s, %s)" % (flag, name, got_ok, got_reason, want_ok, want_reason))
            else:
                print("%s %-22s -> %s" % (flag, name, got_reason))
        print("\n%d/%d filter cases correct" % (len(cases) - bad, len(cases)))
        return 1 if bad else 0

    print("harvesting (filters are fixed in the preregistration)")
    rows, funnel = harvest(args.pages)
    kept, reasons = [], {}
    for r in rows:
        good, why = body_ok(r["body"])
        reasons[why] = reasons.get(why, 0) + 1
        if good:
            kept.append(r)
    funnel["after_body_filters"] = len(kept)
    funnel["drop_reasons"] = reasons
    print("\n%d unique issues -> %d candidates" % (len(rows), len(kept)))
    for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]):
        print("  %-22s %d" % (k, v))

    fields = ["issue_url", "repo", "language", "label", "title", "created_at", "closed_at", "body"]
    with open(HERE / "candidates.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(kept)

    rng = random.Random(args.seed)
    selected = []
    for lang in LANGS:
        pool = [r for r in kept if r["language"] == lang]
        # one task per repository, so a single project cannot supply several tasks
        by_repo, order = {}, []
        for r in pool:
            if r["repo"] not in by_repo:
                by_repo[r["repo"]] = r
                order.append(r["repo"])
        rng.shuffle(order)
        picked = [by_repo[k] for k in order[:N_PER_LANG]]
        if len(picked) < N_PER_LANG:
            print("  WARNING: only %d %s candidates after one-per-repo; widen --pages" % (len(picked), lang))
        selected += picked
    funnel["selected"] = len(selected)
    funnel["seed"] = args.seed
    with open(HERE / "tasks_selected.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(selected)
    (HERE / "fetch_funnel.json").write_text(json.dumps(funnel, indent=2) + "\n", encoding="utf-8")

    print("\nselected %d tasks (seed %d)" % (len(selected), args.seed))
    for r in selected:
        print("  %-10s %-34s %s" % (r["language"], r["repo"][:34], r["title"][:60]))
    print("\n-> candidates.csv, tasks_selected.csv, fetch_funnel.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
