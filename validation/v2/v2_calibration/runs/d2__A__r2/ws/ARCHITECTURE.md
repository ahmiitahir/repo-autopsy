# Architecture

A small TypeScript library with a per-key-expiring in-memory cache and a token-bucket rate limiter. Both take an injectable clock so tests are deterministic.

Commands: `npm start` (build + run demo), `npm test` (build + run tests).

## Source files

- `src/clock.ts` — Defines the `Clock` type and the default `systemClock`.
- `src/cache/types.ts` — Option types for the cache.
- `src/cache/ttl-cache.ts` — `TtlCache`, an in-memory cache with per-key TTL expiry.
- `src/ratelimit/token-bucket.ts` — `TokenBucket`, a single token-bucket limiter.
- `src/ratelimit/rate-limiter.ts` — `RateLimiter`, one token bucket per key.
- `src/index.ts` — Public entry point re-exporting the library API.
- `src/demo.ts` — Demo script run by `npm start`.
- `tests/cache.test.ts` — Tests for `TtlCache` expiry behaviour.
- `tests/ratelimit.test.ts` — Tests for `TokenBucket` and `RateLimiter`.

## Dependencies

src/cache/ttl-cache.ts -> src/clock.ts
src/cache/ttl-cache.ts -> src/cache/types.ts
src/ratelimit/token-bucket.ts -> src/clock.ts
src/ratelimit/rate-limiter.ts -> src/clock.ts
src/ratelimit/rate-limiter.ts -> src/ratelimit/token-bucket.ts
src/index.ts -> src/cache/ttl-cache.ts
src/index.ts -> src/cache/types.ts
src/index.ts -> src/ratelimit/token-bucket.ts
src/index.ts -> src/ratelimit/rate-limiter.ts
src/index.ts -> src/clock.ts
src/demo.ts -> src/index.ts
tests/cache.test.ts -> src/cache/ttl-cache.ts
tests/ratelimit.test.ts -> src/ratelimit/token-bucket.ts
tests/ratelimit.test.ts -> src/ratelimit/rate-limiter.ts
