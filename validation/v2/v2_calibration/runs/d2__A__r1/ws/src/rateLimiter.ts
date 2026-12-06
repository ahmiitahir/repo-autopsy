import { Clock, systemClock } from "./clock";

/** Token-bucket limiter: holds up to `capacity` tokens, refilled at `refillPerSec`. */
export class TokenBucket {
  private tokens: number;
  private last: number;

  constructor(
    private capacity: number,
    private refillPerSec: number,
    private clock: Clock = systemClock,
  ) {
    if (capacity <= 0 || refillPerSec <= 0) throw new RangeError("capacity and refillPerSec must be > 0");
    this.tokens = capacity;
    this.last = clock.now();
  }

  private refill(): void {
    const now = this.clock.now();
    const elapsedSec = Math.max(0, now - this.last) / 1000;
    this.tokens = Math.min(this.capacity, this.tokens + elapsedSec * this.refillPerSec);
    this.last = now;
  }

  /** Try to consume `n` tokens; returns true if allowed. */
  tryConsume(n = 1): boolean {
    this.refill();
    if (n > this.tokens) return false;
    this.tokens -= n;
    return true;
  }

  get available(): number {
    this.refill();
    return this.tokens;
  }
}

/** One independent bucket per key (e.g. per user or IP). */
export class KeyedRateLimiter {
  private buckets = new Map<string, TokenBucket>();

  constructor(
    private capacity: number,
    private refillPerSec: number,
    private clock: Clock = systemClock,
  ) {}

  allow(key: string, n = 1): boolean {
    let b = this.buckets.get(key);
    if (!b) {
      b = new TokenBucket(this.capacity, this.refillPerSec, this.clock);
      this.buckets.set(key, b);
    }
    return b.tryConsume(n);
  }
}
