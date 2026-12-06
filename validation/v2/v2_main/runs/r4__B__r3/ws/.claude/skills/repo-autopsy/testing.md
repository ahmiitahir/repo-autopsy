# Testing

Evidence: LLM-signal repositories had a much higher test-to-source ratio than human repositories (median 0.159 vs 0.0055; Cliff's d 0.25, Holm p<.001) and CI workflows in 60% vs 38% of repositories (secondary outcome). About 31% of repositories in both arms had no tests. Keep the strength and close the gap.

- Add tests in the same change as the code. A new module without tests is incomplete.
- Cover the decision points of every function above complexity 5: one test per branch.
- Test failure paths (bad input, missing file, network error), not only the happy path.
- Python: `pytest`. TypeScript: `vitest` or `jest`.
- New projects get a CI workflow that installs, lints, runs tests and the security checks on every push. In an existing project without CI, suggest it in the report; do not add it unasked.
- Do not weaken or delete an existing test to make a change pass; explain the conflict instead.
