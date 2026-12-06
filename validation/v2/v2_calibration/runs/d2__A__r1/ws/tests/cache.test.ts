import test from "node:test";
import assert from "node:assert/strict";
import { TtlCache } from "../src/cache";
import { ManualClock } from "../src/clock";

test("entries expire per key", () => {
  const clock = new ManualClock();
  const c = new TtlCache<string, number>(1000, clock);
  c.set("x", 1, 100);
  c.set("y", 2);
  clock.advance(100);
  assert.equal(c.get("x"), undefined);
  assert.equal(c.get("y"), 2);
  clock.advance(900);
  assert.equal(c.get("y"), undefined);
});

test("purge and size count only live entries", () => {
  const clock = new ManualClock();
  const c = new TtlCache<string, number>(50, clock);
  c.set("a", 1);
  c.set("b", 2, 500);
  clock.advance(60);
  assert.equal(c.size, 1);
  assert.equal(c.purge(), 0);
});

test("delete removes a key", () => {
  const c = new TtlCache<string, number>(1000, new ManualClock());
  c.set("a", 1);
  assert.equal(c.delete("a"), true);
  assert.equal(c.has("a"), false);
});
