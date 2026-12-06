# Dependencies

Evidence: 81% of LLM-signal and 98% of human repositories had a dependency with a known high-severity advisory (Holm p .003). Do not read this as a coding-practice difference: human repositories were frozen at a 2022 snapshot and had more time to collect advisories. It does show that almost every repository carries known vulnerable packages.

- Before finishing, run a dependency vulnerability scan (see `checks.md`) and update packages with high-severity advisories when a compatible fix exists.
- Commit a lock file. Pin versions for applications; use ranges for libraries.
- Add a dependency only when needed; prefer the standard library for small tasks.
- Do not invent package names. Confirm a package exists in the registry before adding it.
- Report vulnerabilities you could not fix and why.
