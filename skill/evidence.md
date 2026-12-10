# Evidence summary (for quoting)

Source studies: (1) matched study of 144 pairs of LLM-signal and human repositories (288 total, Python and JS/TS; human repositories snapshotted before June 2022); (2) Claude Sonnet 5.5 architecture assessments at five prompt levels (166 runs, 26 repositories). Both are observational or small. "LLM-signal" means indirect signals of LLM-assisted authorship.

| Rule area | Result | Strength |
|---|---|---|
| Complexity | Share of functions above CC 10: d 0.46; P90 CC: d 0.37 (Holm p<.001); holds after size adjustment | Holm-significant |
| Import cycles | Human repos had more files in cycles (d -0.20, Holm p<.001); holds in JS/TS pairs and Tier A repos, not in Python pairs alone (p .249) | Holm-significant |
| Duplication | Human repos had more duplicated lines (d -0.23, Holm p .011 over all 144 pairs) but the gap is not significant in any subset (JS/TS .211, Python .104, Tier A repos only 1.000) | Weak lead; keep the rule as standard practice |
| Tests | LLM-signal repos had higher test ratio (d 0.25, Holm p<.001); 31% of repos have no tests | Holm-significant |
| Log and format strings (JS) | 28 pairs LLM-signal only vs 0 (Holm p 1e-7) | Holm-significant, low severity |
| DRF throttling | 14 human repos lacking vs 0 (Holm p .002) | Holm-significant |
| Other security rules | Mostly descriptive; counts concentrated in a few repositories | Descriptive or standard practice |
| Secrets | 25.7% vs 25.0% of latest trees; raw scan was 78% false positives in a labelled sample | Descriptive |
| Dependencies | 81% vs 98% with high-severity advisory; confounded by snapshot age | Confounded |
| Architecture claims | Accuracy flat across prompt levels; risks 6.9 to 10.7; missing paths 1.9% to 3.7% | Mixed, one model |

Full table with caveats: `rules.csv` in the project repository.
