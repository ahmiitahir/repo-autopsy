import { TtlCache, TokenBucket, KeyedRateLimiter, ManualClock } from "./index";

const clock = new ManualClock();

console.log("== TtlCache ==");
const cache = new TtlCache<string, string>(1000, clock);
cache.set("a", "short-lived", 500);
cache.set("b", "default-ttl");
console.log("t=0    a:", cache.get("a"), "b:", cache.get("b"));
clock.advance(600);
console.log("t=600  a:", cache.get("a"), "b:", cache.get("b"));
clock.advance(500);
console.log("t=1100 a:", cache.get("a"), "b:", cache.get("b"), "size:", cache.size);

console.log("== TokenBucket (capacity 3, 1 token/sec) ==");
const bucket = new TokenBucket(3, 1, clock);
console.log("burst:", [1, 2, 3, 4].map(() => bucket.tryConsume()));
clock.advance(2000);
console.log("after 2s:", [1, 2, 3].map(() => bucket.tryConsume()));

console.log("== KeyedRateLimiter (capacity 1) ==");
const keyed = new KeyedRateLimiter(1, 1, clock);
console.log("alice:", keyed.allow("alice"), keyed.allow("alice"), "bob:", keyed.allow("bob"));
