import test from "node:test";
import assert from "node:assert/strict";
import { TokenBucket, KeyedRateLimiter } from "../src/rateLimiter";
import { ManualClock } from "../src/clock";

test("bucket allows burst up to capacity then rejects", () => {
  const b = new TokenBucket(2, 1, new ManualClock());
  assert.equal(b.tryConsume(), true);
  assert.equal(b.tryConsume(), true);
  assert.equal(b.tryConsume(), false);
});

test("bucket refills over time but not beyond capacity", () => {
  const clock = new ManualClock();
  const b = new TokenBucket(2, 1, clock);
  b.tryConsume(2);
  clock.advance(1000);
  assert.equal(b.tryConsume(), true);
  assert.equal(b.tryConsume(), false);
  clock.advance(100000);
  assert.equal(b.available, 2);
});

test("keyed limiter isolates keys", () => {
  const l = new KeyedRateLimiter(1, 1, new ManualClock());
  assert.equal(l.allow("a"), true);
  assert.equal(l.allow("a"), false);
  assert.equal(l.allow("b"), true);
});

test("invalid config throws", () => {
  assert.throws(() => new TokenBucket(0, 1));
});
