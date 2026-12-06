import test from "node:test";
import assert from "node:assert/strict";
import { TtlCache } from "../src/cache/ttl-cache";

test("entries expire per key", () => {
  let t = 0;
  const c = new TtlCache<number>({ defaultTtlMs: 100 }, () => t);
  c.set("a", 1);
  c.set("b", 2, 500);
  t = 99;
  assert.equal(c.get("a"), 1);
  t = 100;
  assert.equal(c.get("a"), undefined);
  assert.equal(c.get("b"), 2);
  t = 500;
  assert.equal(c.get("b"), undefined);
});

test("purge and size ignore expired", () => {
  let t = 0;
  const c = new TtlCache<number>({ defaultTtlMs: 10 }, () => t);
  c.set("a", 1);
  c.set("b", 2, 100);
  t = 50;
  assert.equal(c.size, 1);
});
