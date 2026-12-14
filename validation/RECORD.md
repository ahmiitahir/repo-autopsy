# Research record

Every study run in this project, in order, with what each one measured, what came out, where the data
sits and what the result may and may not be used to claim. Kept because this body of work is likely to
become a paper of its own (see the last section), and because a result that cannot be traced back to its
data is not a result.

Rule for this file: a study is listed whether it succeeded, failed or was abandoned, and a null is
recorded in the same words as a positive. Where a number was captured in a working session and the
script was not retained, that is stated rather than hidden.

## Index

| # | Study | Date (2026) | Design | N | Headline | Data |
|---|---|---|---|---|---|---|
| 1 | Paper 1, matched repository study | to 22 Nov | 1:1 matched observational, 12 preregistered outcomes, Holm | 144 pairs, 288 repos | Complexity, cycles, duplication, tests differ; security findings per KLOC do not | `../evidence/`, research repo `Paper1_Results/`, `pipeline/` |
| 2 | Paper 2, architecture description at 5 prompt levels | to Nov | Within-repo, 5 levels, Friedman + Wilcoxon/Holm | 166 assessments, 26 repos | More specification does not improve accuracy; it increases verbosity, self-rating and invented paths | research repo `Paper2_Results/` |
| 3 | Paper 3, focused review | Nov | Review of 29 studies plus triangulation | 29 studies | Security dominates the literature; almost nothing measures in-the-wild repositories | research repo `Paper3_Results/` |
| 4 | Phase 1, rule derivation | 28 Nov | Per-rule exact McNemar over the 144 pairs, Holm across 18 rules | 22 rules | 2 rules survive Holm; most are standard practice | `../evidence/evidence.md`, `../evidence/data/` |
| 5 | CARBON rounds 1 and 2 | 2 Dec | Independent AI assessment of the server | 11 issues | Real crashes found, including a failed gitleaks run that looked like a clean history | fixed in 0.1.3 and 0.2.1 |
| 6 | Phase 4 v2 calibration | 6 Dec | Condition A only, 2 runs per task | 29 tasks, 58 runs | 18 of 24 safety-scored tasks already at 1.0 without the skill | `v2/v2_calibration*/results.csv` |
| 7 | Phase 4 v2 pilot | 5 Dec | A, B, C on 3 tasks | 9 runs | Harness works end to end | `v2/v2_pilot/results.csv` |
| 8 | Phase 4 v2 main run | 6 Dec | A, B, C, 3 repeats, preregistered | 54 runs, $3.27 | **Null.** Holm p = 1.0 on both contrasts | `v2/v2_main/results.csv` |
| 9 | Held-out grader pilot | 6 Dec | Condition A only, new tasks | 8 runs | Found a grader fault: apps that dial a checked IP could not pass | `v2/v2_h_pilot/results.csv` |
| 10 | Held-out main run | 6 Dec | A, B, C, 3 repeats, 8 new tasks | 72 runs, $7.24 | **Primary not met** (Holm p 0.25); secondary significant; 7 of 24 unsafe runs without the skill, 0 of 48 with it | `v2/v2_h_main/results.csv`, `RESULTS_v05_heldout.md` |
| 11 | Independent re-analysis | 10 Dec | Recompute Paper 1 and Paper 2 from raw data with separate code | 12 + 11 outcomes | Everything reproduces to the digit; 6 documentation defects found and fixed | this file, `../README.md` history |
| 12 | Precision study | 10–11 Dec | Scan unseen corpora at three server versions | 901,314 lines | 70 findings → 31 after narrowing six checks; none of the original 36 in corpus A actionable | `precision-study/` |
| 13 | CARBON round 3 | 10–11 Dec | Independent assessment of the 0.2.4 scan pipeline | 10 checks | 3 defects, one a false negative that silenced real findings | `../mcp-server/.carbon/`, fixed in 0.2.5 |
| 14 | Scanner recall study | 12–13 Dec | 258 real advisories, scanned at the pre-fix commit, preregistered | 247 in denominator | **18 of 247, 7%.** Amendment 1's hypothesis refuted | `scanner-recall/` |
| 15 | Scanner comparator | 14 Dec | Same pre-fix repositories, Semgrep 1.189.0, same scoring function, paired exact McNemar | 246 shared denominator | **18 of 246 each, p = 1.00.** Only 11 of 25 hits shared; union 10.2%. Addendum 2's prediction refuted. Semgrep quieter: 476 findings per hit against 797 | `scanner-recall/COMPARATOR_RESULTS.md` |
| 17 | Findings dump and mapping defect | 14 Dec | Per-rule and per-finding dump over the same corpus; replication of study 14 | 256 targets, 15,593 findings | **Replication clean** (226 targets scored in both, 0 disagreements, 18 hits each). Found 6 of 15 mapped rule ids name rules the scanner cannot emit; corrected figure 22 of 246, disclosed post-hoc. `format-string-log` is 65% of all findings | `scanner-recall/findings_*.jsonl`, Addendum 4 |
| 16 | Blind task set | designed 13 Dec, **not yet run** | Tasks harvested from pre-2026 GitHub feature requests; safety checks labelled rule-covered or rule-uncovered before running | 16 tasks, 144 runs planned | Pending. Co-primary is the rule-uncovered effect | `blind-tasks/` |

## Companion repository

The data and pipeline for studies 1 to 4 live in **`ahmiitahir/repo-autopsy-research`** (private), placed
under version control on 13 December 2026: the corpus pipeline as `pipeline/`, and the three result packs
as `Paper1_Results/`, `Paper2_Results/` and `Paper3_Results/`. Before that date they existed only as loose
folders on one disk with no backup.

They are kept apart on purpose. This repository has to stay one clean timeline, because the integrity of
its preregistered experiments rests on commit timestamps sitting in the same history as the code they
govern. The other has a different job: hold the raw material safely and make it citable. Studies 5 to 14,
and every preregistration, stay here.

## Notes on individual studies

**8 and 10, the two experiments on what Claude writes.** Both are preregistered in
`PREREGISTRATION_v2.md`, with five dated amendments. Git proves the plan preceded the data in both
cases: the preregistration was committed at 13:10 UTC on 6 December and the first main-run session
started at 13:17 UTC; Amendment 4 landed two and a half hours before the held-out run and Amendment 4b
twenty minutes before. The primary test failed in both. The held-out run could not have passed as
designed, because four of its eight tasks were already perfect without the skill, which caps the
smallest achievable p at 0.125; the preregistration wrongly said otherwise and that error is recorded in
`RESULTS_v05_heldout.md`.

**12 and 14 are halves of one question.** Precision on unseen code is 0.015 findings per KLOC on
third-party projects; recall against real advisories is 7%. Quoting either alone misleads, because
silence scores perfectly on the first and zero on the second.

**14 contains a refuted hypothesis, deliberately.** Amendment 1 predicted that library repositories
would be out of the scanner's reach. The split came out 7% for application-style against 8% for
library-style. The amendment said in advance that this would mean the reading was wrong, and
`scanner-recall/analysis.md` reports it as wrong.

**What the scanner is actually good at, by measurement.** Eight of the 18 recall hits are `eval-exec`,
and eval injection is the only class with respectable recall at 8 of 22. The SSRF rule, which the 0.5
release was built around, found one real SSRF in 24. Path traversal found none in 24. Python targets
hit at 12%, npm at 2%.

**Study 15, the comparator. Result: level, and the prediction was wrong.** The recall study's 7% was the
project's most quoted number and the least interpretable. Nothing in that study says whether a tool of this kind should find 7%, 30% or 2% of what
gets fixed in the wild, and the three possibilities imply different next steps. The comparator runs other
scanners over the identical checkouts, scored by the identical function, so the only difference between
rows is the scanner. The mapping-free metric is primary there, because our rule-to-CWE table is hand-written
while a comparator's comes from its own rule metadata; reporting the hand-mapped metric as primary in a
between-tool comparison would be comparing our mapping with their metadata. The prediction is recorded in
Addendum 2, including the outcome that would be flattering to us and why it would still be reported. That
is the outcome that occurred: Semgrep found 18 of 246 against this scanner's 18 of 246, p = 1.00, with only
11 of the 25 hits shared. The prediction that Semgrep would do better, and would do best on SSRF and path
traversal, is refuted; it found none of either. The honest qualifier is that this is Semgrep's free pack on
the 12 classes this scanner has rules for, and that Semgrep reached the same recall with 40% fewer findings,
which is the one dimension where this scanner is measurably worse.

**Study 16, the blind task set.** Separates two objections that have been treated as one. Task provenance
is fixable and is fixed: the tasks come from feature requests filed before the skill existed, by people who
have not seen it, and any issue whose own text raises security is discarded so that the task never asks for
what is being measured. Check provenance is not fixable, because the checks must be written by someone who
knows what to check. So the overlap is measured instead of denied: each safety check is labelled
rule-covered or rule-uncovered before any run, and the rule-uncovered effect is a co-primary outcome. The
expectation on record is that it will be small or zero, and that the finding in that case is "the skill
does what its 22 rules say and no more" rather than anything about safer code in general.

**Study 17, and the defect it found.** The instrumentation run was added to answer two questions the first
run could not, and it answered a third that nobody asked. Six of the fifteen rule ids in the preregistered
CWE mapping named rules the scanner does not emit, so those CWE rows could never score. The failure was
silent by construction: a rule that never matches is indistinguishable from a rule that matches nothing.
Correcting only those ids gives 22 of 246 instead of 18. The correction is post-hoc, was prompted by reading
the candidate table, and favours us, so Addendum 4 records it beside the published figure and not in place
of it. The run also replicated study 14 exactly on every target scored in both, which is the first
independent replication of a recall figure in this project.

Three real rules remain unmapped to any CWE: `eval` (JavaScript eval and Function), `postmessage-wildcard`
and `insecure-ws`. Mapping them is **not** covered by Addendum 4, which licenses only the replacement of
nonexistent identifiers. `eval` alone would convert six further targets, which is exactly why it is a
Route B question under Addendum 3 and not a free correction.

## Known gaps in the record

- The pre-0.2.4 corpus scans in study 12 were captured in session; the scripts were ad-hoc and are not
  retained. `precision-study/scan_corpus.py` reproduces them from any commit.
- Corpus B of study 12 is the author's own test applications: not redistributable, not independent.
- The 288 study repositories of Paper 1 are not stored; `pipeline/data/repo_metrics.csv` in the research
  repository holds the per-repository measurements the analysis used, pinned by `corpus_manifest.csv`, and
  study 11 reproduced the published tables from it.
- The secret-labelling sheets in the research repository are redacted: credential-shaped values from the
  288 public repositories were replaced in the `context` column of two files. Labels and counts are
  untouched. See `REDACTIONS.md` there.
- Raw run folders under `v2/*/runs/` are excluded from git: the transcripts carry local paths. They
  exist on the author's machine only.
- No developer outside the project has used the tool. Nothing here measures whether its findings are
  worth acting on; by hand-reading in study 12, none of 36 were.
- Studies 1 to 3 have co-authors on the papers; the product, the code and studies 6 to 14 are the
  author's own work.

## A paper from this

The product is the smaller story. The method is the larger one: nobody shipping AI coding skills or MCP
servers can say whether they work, and this project has a worked procedure for finding out, applied
honestly enough to produce three nulls and one refuted hypothesis.

**Working title.** Does your AI coding aid actually work? A preregistered evaluation of a rules skill
and a static scanner.

**Questions.** RQ1: does giving an LLM a rules skill change the security of the code it writes?
RQ2: how often does the accompanying scanner report something on code written by other people?
RQ3: how much of what matters does it find, measured against real published vulnerabilities?

**Contributions.** A three-arm harness for coding agents with hidden-check graders, isolation and
manipulation checks, and a socket-level fake internet that lets an app which pins its own IP still be
tested. A replay method that scores a scanner against advisories at the pre-fix commit. A
preregistration discipline carried through five amendments, two failed primaries and one refuted
amendment. The measurements above, including the nulls.

**What it would need before submission.** The independent task set written by people who have not read
the skill, to answer the teaching-to-the-test objection in RQ1. A second model, so RQ1 is not one
model and one harness. A held-out split of the 229 recall misses, used for rule development and then
reported only on the sealed half. The related-work section, which Paper 3 already largely covers.

**Candidate venues.** Software-engineering venues that take empirical evaluation of AI tooling, and the
registered-report tracks in particular, since the preregistration is the strongest part of the design.
