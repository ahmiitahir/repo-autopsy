# Secrets

Evidence: secret-like strings appeared in the latest tree of about a quarter of repositories in both arms (25.7% vs 25.0%). Raw scanners over-report: in a labelled sample of 120 scanner hits, 93 were false positives and 10 true positives. Treat these as standard practice, not as measured differences.

- Read credentials from environment variables or a secrets manager. Never write keys, tokens, passwords or private keys into source, tests, notebooks or example configs.
- Keep `.env` in `.gitignore` and commit a `.env.example` with placeholder names only.
- Use obvious placeholders in examples (`YOUR_API_KEY`), not realistic-looking values.
- Do not print secrets in logs or error messages.
- A secret that was ever committed is compromised: rotate it. Removing it from the latest commit does not remove it from history.
- Run a secret scan before committing (see `checks.md`).
