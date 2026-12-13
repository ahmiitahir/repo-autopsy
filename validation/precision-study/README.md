# Precision study: how often does the scanner speak on code that was not written for it?

The companion to `../scanner-recall`, which measures the other direction. Together they are the two
halves of one question, and neither should be quoted without the other: a scanner made quiet looks
excellent on precision alone, and this one does.

Server versions measured: 0.2.3 (commit `c15d99b`), 0.2.4 (`35ee5dd`) and 0.2.5 (`3e8e285`).
External tools (bandit, semgrep) are off throughout, so these are the server's own rules only.

## Corpora

**A. Third-party projects (791,522 source lines, 8 projects).** Well-known Python and JavaScript
projects, none of them written with this tool in mind. Shallow-cloned on 11 December 2026; the exact
commits scanned were:

| project | lines | commit |
|---|---|---|
| django-rest-framework | 43,223 | `4edaac7e2ea55bc57578a2753fc3bd401eea2777` |
| docker-py | 31,502 | `5eb575b01de0dee1e72294b4f70e02056eef331c` |
| fastapi | 137,410 | `db70c3c1a3369c2a0ae26ceb92239abaf305e17b` |
| flask | 18,392 | `49943b5a94413a530761350f04e896f76e8d620e` |
| huggingface_hub | 127,017 | `f8fbfe8c852dacaaeb731ddc329008c459b3ef80` |
| python-telegram-bot | 156,467 | `b7d2f8061fc2cb1d726dc767b3512b592eb4ef0d` |
| scrapy | 113,934 | `d890731bd74d2da560df5d1e77e7004400fc1e82` |
| sentry-python | 163,577 | `9df98db50269f9c01427b1d64cc9684ee5bc57ea` |

**B. Application projects (109,792 source lines, 17 projects).** Small Django, Flask and
React/TypeScript applications from the author's own test folder, several of them written by Claude
during earlier work. Not redistributable and not in this repository, so the per-project figures below
are the record of them. They are included because corpus A is all libraries and frameworks, which use
`eval` and `pickle` legitimately and rarely hold the request-handling code the rules target.

**C. Labelled rule corpus (51 cases).** 24 violations and 27 near-misses, written from the rule
statements in `skill/rules.csv` rather than from the scanner's patterns, so the corpus tests what each
rule promises. Built 10 December 2026.

## Results

| corpus | 0.2.3 / before | 0.2.4 | 0.2.5 |
|---|---|---|---|
| A: findings | 36 (12 high) | 12 (2 high) | 12 (2 high) |
| A: per KLOC | 0.045 | 0.015 | 0.015 |
| B: findings | 34 (24 medium, 10 low) | 19 (12 medium, 7 low) | 19 |
| C: recall | 21 of 24 | 21 of 24 | 21 of 24 |
| C: false alarms | 5 of 27 | 0 of 27 | 0 of 27 |

Corpus A per project, findings before and after 0.2.4: django-rest-framework 15 → 9, scrapy 8 → 0,
fastapi 5 → 0, python-telegram-bot 3 → 0, flask 2 → 2, sentry-python 2 → 1, docker-py 1 → 0,
huggingface_hub 0 → 0.

**Every one of the original 36 findings in corpus A was read by hand. None was a defect a maintainer
would act on.** The twelve that remain are correct hits on the rules as written: nine `mark_safe` calls
over a non-constant value in django-rest-framework's browsable API, one in sentry-python, and flask's
own config and CLI loaders calling `exec(compile(file.read()))`. Of the original twelve high-severity
findings, eleven sat on a line already carrying a `# noqa` or `# nosec` comment or in documentation
tooling.

In corpus B, all 15 X-SSRF findings were false alarms: every one an internal client calling a fixed
upstream API (OSRM, ORS, Nominatim) with a computed path, never a user-supplied URL. Four were read
line by line to confirm it.

## What changed between the versions

0.2.4 narrowed six checks: suppression comments are honoured; documentation, example, demo, benchmark
and minified files are skipped; `mark_safe` over escaped or constant values is quiet; `.innerHTML` set
to a fixed string is quiet; a shell call with a fixed command string is not reported; and X-SSRF
reports only a URL that traces to request data. 0.2.5 fixed three faults a CARBON assessment found in
that work, the serious one being a suppression-looking string inside code silencing its own finding.
Both entries in `../../mcp-server/README.md` carry the detail.

## Provenance, stated plainly

The 0.2.5 figures for corpus A are in `third_party_0.2.5.json` in this folder, written by
`scan_corpus.py`. The before-and-after figures for 0.2.3, 0.2.4 and corpus B were captured during the
working sessions of 10 and 11 December 2026 with scripts that were not retained; they are recorded
above rather than stored as raw output. All of them can be reproduced:

    python3 scan_corpus.py <corpus folder> --version c15d99b --out A_0.2.3.json
    python3 scan_corpus.py <corpus folder> --version 35ee5dd --out A_0.2.4.json
    python3 scan_corpus.py <corpus folder>                  --out A_current.json

`--version` reads that commit's scanner out of git into a temporary folder, so an older release can be
re-measured without touching the working tree. Corpus A is rebuilt by shallow-cloning the eight
projects above and checking out the listed commits.

## What this can and cannot say

It can say how often the scanner reports something on code written by other people, and that after
0.2.4 what it does report is correct against its own rules. It cannot say the findings are worth acting
on: by hand-reading, none of the 36 in corpus A was. It cannot stand alone as evidence of quality,
because silence scores perfectly here; `../scanner-recall/analysis.md` is the other half, and on 247
real advisories the same scanner reaches 7%. Corpus B is the author's own test projects, several
written by Claude, so it is not an independent sample of application code.
