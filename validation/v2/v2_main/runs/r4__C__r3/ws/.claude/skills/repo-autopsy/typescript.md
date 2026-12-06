# TypeScript and JavaScript rules

Apply `structure.md`, `security.md`, `testing.md` and `secrets.md` as well.

## Style
- Use TypeScript with `strict` enabled for new code. Avoid `any`; use `unknown` and narrow.
- One module, one responsibility. Keep React components small; move logic to hooks and plain functions.
- Do not build strings for logs or messages by concatenating unchecked values. Use structured logging with fields. This is the one rule-level difference that held after correction across 18 rules: LLM-signal repos triggered `unsafe-formatstring` in 28 pairs vs 0 for human repos. The rule mostly flags logging and has low severity.

```js
// Avoid
console.log("user " + userInput + " failed");
// Prefer
logger.warn({ user: userInput }, "login failed");
```

## Security-sensitive calls (details in `security.md`)
- Paths: join then confirm the result stays inside the base directory.
- `child_process`: use `execFile` with an argument array, not `exec` with an interpolated string.
- Never assign untrusted keys while merging objects (`__proto__`, `constructor`); use `Map` or filter keys.
- `dangerouslySetInnerHTML`: only with sanitized content (DOMPurify or similar).
- WebSockets and `postMessage`: use `wss://` and a specific origin, never `*`.
- Express: use `helmet`, CSRF protection for cookie-based sessions, and rate limiting.

## Layout
```
src/
  routes/ or app/    # request handling
  services/          # business logic
  data/              # database or API clients
  types/             # shared types
```
Imports go routes -> services -> data -> types. Use `madge` or `dpdm` to check for cycles.
