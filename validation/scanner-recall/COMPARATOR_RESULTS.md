# Comparator results: 18 of 246, and so is Semgrep

Run 14 December 2026 under Addendum 2 of `PREREGISTRATION_scanner_recall.md`, which was written before
any comparator had been run. Semgrep 1.189.0, rule pack `p/security-audit`, exact command in
`scanner_meta.json`. Analysis by `compare_recall.py`, independently recomputed from the two results files.

## The result

| | repo-autopsy 0.2.5 | Semgrep 1.189.0 |
|---|---|---|
| class-matched recall (`class_line_hit_w10`) | **18 / 246 = 7.3%** | **18 / 246 = 7.3%** |
| mapping-free recall (`any_line_hit_w10`, the preregistered primary) | 37 / 246 = 15.0% | 28 / 246 = 11.4% |
| findings over the corpus | 14,348 | 8,569 |
| findings per class-matched hit | 797 | 476 |

Paired, class-matched: both 11, only repo-autopsy 7, only Semgrep 7, neither 221. **Exact two-sided
McNemar p = 1.0000.** On the preregistered primary, the mapping-free metric: both 20, only repo-autopsy 17,
only Semgrep 8, p = 0.1078. Neither contrast is significant, and Holm over the family of two changes
nothing.

The shared denominator is 246 rather than 247 because it requires the git stage to have delivered for both
scanners, and the two runs lost different targets to network timeouts (2 fetch failures common to both,
9 stage timeouts in the first run, 1 in the comparator run, none overlapping). The scanner's own headline
figure on its own denominator is unchanged at 18 of 247.

## Correction notice (Addendum 4)

After this was written, the findings dump revealed that six of the fifteen rule ids in `CLASS_RULES` named
rules the scanner cannot emit, so several CWE rows could never score a class hit. With only those ids
corrected, this scanner scores **22 of 246** rather than 18, and two of the four additions are CWE-78
targets credited to Semgrep alone in the tables below. That correction is post-hoc and was prompted by
reading the candidate-mapping table, so it is disclosed rather than adopted: see Addendum 4 of the
preregistration.

The **mapping-free** row is unaffected, because it does not depend on rule ids. It was the preregistered
primary for this comparison, and it remains 37 against 28, p = 0.108. Use that row when comparing the two
tools; treat the class-matched row below as measured with a known-defective mapping.

## The prediction was wrong

Addendum 2 recorded, before the run: Semgrep would score higher than 7%, and the gap would be widest on
SSRF and path traversal, because its rule set is larger and its taint analysis crosses functions.

Both halves are refuted. Semgrep scored 7.3%, the same as this scanner to within one target. On SSRF it
found **0 of 23** where this scanner found 1, and on path traversal **0 of 24**, the same zero. The reasoning
behind the prediction, that a bigger rule set and cross-function taint should translate into finding more
of what gets fixed, does not survive contact with the corpus.

## They find different bugs at the same rate

Only 11 of the 25 vulnerabilities found by either tool were found by both. Running both finds
**25 of 246, 10.2%**, which is 2.8 points more than either alone.

Where both succeed it is mostly the syntactically obvious case: 7 of the 11 shared hits are CWE-95, an
`eval` on a line the fix changed. The unique hits divide by design rather than by quality. This scanner
alone found both npm TLS-verification cases, two SQL injections, and the corpus's only SSRF. Semgrep alone
found three certificate-validation cases, both `nltk` pickle loads, two npm `child_process` cases, and a
weak hash in `paramiko`.

| CWE | repo-autopsy | Semgrep |
|---|---|---|
| 22 path traversal | 0/24 | 0/24 |
| 77 command injection | 1/19 | 0/19 |
| 78 OS command injection | 1/24 | 3/24 |
| 79 XSS | 2/23 | 1/23 |
| 89 SQL injection | 2/23 | 0/23 |
| 94 code injection | 0/21 | 0/21 |
| 95 eval injection | 8/22 | 8/22 |
| 295 certificate validation | 2/24 | 2/24 |
| 327 weak crypto | 0/18 | 1/18 |
| 328 weak hash | 0/2 | 0/2 |
| 502 deserialisation | 1/23 | 3/23 |
| 918 SSRF | 1/23 | 0/23 |

By ecosystem: npm 3/124 against 2/124, pip 15/122 against 16/122. The Python-versus-JavaScript gap
reported in the first study is not specific to this scanner either.

## What this does and does not establish

It establishes that the 7% is not a verdict on this scanner in particular. A mature, well-resourced,
widely deployed tool, on the same 246 pre-fix repositories, scored by the same function, finds the same
fraction. On the evidence here, finding what actually gets fixed is hard for pattern-based scanning rather
than hard for this implementation.

It does not establish that the two tools are equivalent, and three limits matter:

- **This is the free pack.** `p/security-audit` is what a free Semgrep user gets. The paid tier adds
  cross-file taint analysis, which is exactly the capability the prediction leaned on. A fair reading is
  that free-tier Semgrep and this scanner are level; Semgrep's ceiling is untested here.
- **The corpus is this scanner's home ground.** The 12 CWE classes were chosen because this scanner has
  rules for them. Semgrep covers far more classes and languages, none of which this measures. A comparison
  restricted to the slice one tool was built for flatters that tool.
- **Semgrep is quieter for the same recall.** 8,569 findings against 14,348, and 476 per real hit against
  797. That is a real deficit on this side, and it is the one number in this table that is unambiguously
  worse. Equal recall at 1.7x the noise is not parity.

Nothing here measures precision on code without a known vulnerability, which the precision study covers
separately, and nothing here measures whether a developer acts on a finding.

## Consequence for what gets built next

The first study's reading, that recall should be raised, is weakened: the obvious comparator cannot raise
it either. The 14 of 25 found by only one tool is the more useful signal, and it points at complementarity
rather than at a deficit to close. The remaining defensible product work is the noise ratio, where this
scanner is behind on measured evidence, and the JavaScript rule-to-class mapping, where the mapping-free
metric already shows findings landing correctly under the wrong label.
