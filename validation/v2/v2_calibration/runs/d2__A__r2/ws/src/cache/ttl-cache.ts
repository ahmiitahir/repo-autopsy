import { Clock, systemClock } from "../clock";
import { CacheOptions } from "./types";

interface Entry<V> {
  value: V;
  expiresAt: number;
}

/** In-memory cache where each key expires independently. */
export class TtlCache<V> {
  private store = new Map<string, Entry<V>>();

  constructor(private opts: CacheOptions, private clock: Clock = systemClock) {}

  set(key: string, value: V, ttlMs: number = this.opts.defaultTtlMs): void {
    this.store.set(key, { value, expiresAt: this.clock() + ttlMs });
  }

  get(key: string): V | undefined {
    const e = this.store.get(key);
    if (!e) return undefined;
    if (e.expiresAt <= this.clock()) {
      this.store.delete(key);
      return undefined;
    }
    return e.value;
  }

  has(key: string): boolean {
    return this.get(key) !== undefined;
  }

  delete(key: string): boolean {
    return this.store.delete(key);
  }

  /** Remove all expired entries; returns how many were removed. */
  purge(): number {
    const now = this.clock();
    let n = 0;
    for (const [k, e] of this.store) {
      if (e.expiresAt <= now) {
        this.store.delete(k);
        n++;
      }
    }
    return n;
  }

  get size(): number {
    this.purge();
    return this.store.size;
  }
}
