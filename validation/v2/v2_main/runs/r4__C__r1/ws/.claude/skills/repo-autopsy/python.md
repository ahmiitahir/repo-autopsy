# Python rules

Apply `structure.md`, `security.md`, `testing.md` and `secrets.md` as well. Evidence note: Python pairs showed larger complexity effects (share above complexity 10: d 0.66 in Python vs 0.38 in JS/TS).

## Style that keeps complexity down
- Use small functions with type hints. Use `dataclasses` or `pydantic` models instead of dicts with unknown keys.
- Use comprehensions for simple transforms; use a named function when a comprehension needs more than one condition.
- Keep modules under about 400 lines; split by responsibility.

## Security-sensitive calls (details in `security.md`)
- SQL: parameters only. `cursor.execute("... WHERE id = %s", (user_id,))`, never f-strings or `%` formatting inside the query.
- Do not use `eval`, `exec` or `pickle.loads` on external data. Use `json` or `ast.literal_eval`.
- Subprocess: pass a list and leave `shell=False`.
- Django: do not call `mark_safe` on user data; set DRF throttling and password validators in settings.
- URLs: allow only `https` (and `http` when required) before calling `urllib` or `requests` with a user-supplied address.

## Layout
```
app/
  api/            # request handling only
  services/       # business logic
  repositories/   # database access
  models/         # data definitions
tests/
```
Imports go api -> services -> repositories -> models.

## Tools
`ruff` for lint, `bandit` for security (`semgrep` only with a rule set the user chose, see `checks.md`), `lizard` for complexity, `pytest` for tests (see `checks.md`).
