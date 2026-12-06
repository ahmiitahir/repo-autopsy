import test from "node:test";
import assert from "node:assert/strict";
import { TokenBucket } from "../src/ratelimit/token-bucket";
import { RateLimiter } from "../src/ratelimit/rate-limiter";

test("bucket allows burst then refuses, then refills", () => {
  let t = 0;
  const b = new TokenBucket({ capacity: 2, refillPerSec: 1 }, () => t);
  assert.ok(b.tryConsume());
  assert.ok(b.tryConsume());
  assert.ok(!b.tryConsume());
  t = 1000;
  assert.ok(b.tryConsume());
  assert.ok(!b.tryConsume());
});

test("bucket never exceeds capacity", () => {
  let t = 0;
  const b = new TokenBucket({ capacity: 2, refillPerSec: 10 }, () => t);
  t = 100000;
  assert.equal(b.available, 2);
});

test("limiter tracks keys independently", () => {
  const rl = new RateLimiter({ capacity: 1, refillPerSec: 0 }, () => 0);
  assert.ok(rl.allow("a"));
  assert.ok(!rl.allow("a"));
  assert.ok(rl.allow("b"));
});
