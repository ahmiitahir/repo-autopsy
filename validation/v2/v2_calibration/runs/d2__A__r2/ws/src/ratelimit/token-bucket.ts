import { Clock, systemClock } from "../clock";

export interface TokenBucketOptions {
  capacity: number;
  /** Tokens added per second. */
  refillPerSec: number;
}

/** Classic token bucket: bursts up to capacity, refills continuously. */
export class TokenBucket {
  private tokens: number;
  private last: number;

  constructor(private opts: TokenBucketOptions, private clock: Clock = systemClock) {
    this.tokens = opts.capacity;
    this.last = clock();
  }

  private refill(): void {
    const now = this.clock();
    const elapsedSec = Math.max(0, now - this.last) / 1000;
    this.tokens = Math.min(this.opts.capacity, this.tokens + elapsedSec * this.opts.refillPerSec);
    this.last = now;
  }

  /** Try to consume `n` tokens; returns true if allowed. */
  tryConsume(n = 1): boolean {
    this.refill();
    if (this.tokens >= n) {
      this.tokens -= n;
      return true;
    }
    return false;
  }

  get available(): number {
    this.refill();
    return this.tokens;
  }
}
