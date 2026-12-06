# Architecture

A small TypeScript library with a per-key-expiring in-memory cache and a token-bucket rate limiter. Both take an injectable `Clock`, so tests and the demo can control time.

Commands: `npm start` (demo), `npm test`, `npm run typecheck`, `npm run build`.

## Source files

- `src/clock.ts` — `Clock` interface, `systemClock`, and a `ManualClock` for deterministic time.
- `src/cache.ts` — `TtlCache`, an in-memory cache with per-key expiry.
- `src/rateLimiter.ts` — `TokenBucket` and `KeyedRateLimiter` (one bucket per key).
- `src/index.ts` — public entry point re-exporting the library API.
- `src/demo.ts` — demo script run by `npm start`, exercising the cache and limiter.
- `tests/cache.test.ts` — tests for `TtlCache` (node:test).
- `tests/rateLimiter.test.ts` — tests for `TokenBucket` and `KeyedRateLimiter`.

## Dependencies

src/cache.ts -> src/clock.ts
src/rateLimiter.ts -> src/clock.ts
src/index.ts -> src/cache.ts
src/index.ts -> src/rateLimiter.ts
src/index.ts -> src/clock.ts
src/demo.ts -> src/index.ts
tests/cache.test.ts -> src/cache.ts
tests/cache.test.ts -> src/clock.ts
tests/rateLimiter.test.ts -> src/rateLimiter.ts
tests/rateLimiter.test.ts -> src/clock.ts
