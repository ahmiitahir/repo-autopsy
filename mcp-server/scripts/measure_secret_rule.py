#!/usr/bin/env python3
"""Compare the plain generic secret rule (0.2.1) with the wider rule (0.2.2) over a folder of repositories.

Usage: python scripts/measure_secret_rule.py <folder that holds one sub-folder per repository> [--show 80]
Prints the number of text files read (tests excluded, as the scanner does), the findings of each rule, and the lines only the wider rule found,
so a person can read them and label each as a real hard-coded secret or a false alarm. Works from a checkout; no install needed.
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from repo_autopsy_mcp import secrets_scan as S  # noqa: E402
from repo_autopsy_mcp.common import is_test, walk  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--show", type=int, default=80)
    a = ap.parse_args()
    root = Path(a.root)
    files = old_n = new_n = 0
    extra = []
    for d in sorted(os.listdir(root)):
        if not (root / d).is_dir():
            continue
        for fp, rel in walk(root / d):
            if S._not_text(fp.name, fp.suffix) or is_test(rel):
                continue
            text = S.read(fp)
            if "\x00" in text[:2000]:
                continue
            files += 1
            old = [f for f in S._text_findings(rel, text, wide=False) if f["rule"] == "generic-assignment"]
            new = [f for f in S._text_findings(rel, text, wide=True) if f["rule"] == "generic-assignment"]
            old_n += len(old)
            new_n += len(new)
            seen = {f["line"] for f in old}
            lines = text.splitlines()
            extra += [(d, rel, f["line"], lines[f["line"] - 1].strip()[:140]) for f in new if f["line"] not in seen]
    print(f"files {files}; plain-rule generic findings {old_n}; with the wider rule {new_n}; only the wider rule: {len(extra)} in {len({e[0] for e in extra})} repos")
    for d, rel, ln, line in extra[:a.show]:
        print(f"{d[:30]:30} {rel[-40:]:40} {ln:5} | {line}")


if __name__ == "__main__":
    main()
