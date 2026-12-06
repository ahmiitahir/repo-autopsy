import { Clock, systemClock } from "../clock";
import { TokenBucket, TokenBucketOptions } from "./token-bucket";

/** Per-key rate limiter: one token bucket per key. */
export class RateLimiter {
  private buckets = new Map<string, TokenBucket>();

  constructor(private opts: TokenBucketOptions, private clock: Clock = systemClock) {}

  allow(key: string, cost = 1): boolean {
    let b = this.buckets.get(key);
    if (!b) {
      b = new TokenBucket(this.opts, this.clock);
      this.buckets.set(key, b);
    }
    return b.tryConsume(cost);
  }
}
