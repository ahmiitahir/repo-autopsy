import { Clock, systemClock } from "./clock";

interface Entry<V> {
  value: V;
  expiresAt: number;
}

/** In-memory cache where each key has its own time-to-live. */
export class TtlCache<K, V> {
  private store = new Map<K, Entry<V>>();

  constructor(
    private defaultTtlMs: number,
    private clock: Clock = systemClock,
  ) {}

  /** Store a value; ttlMs overrides the default for this key only. */
  set(key: K, value: V, ttlMs: number = this.defaultTtlMs): void {
    this.store.set(key, { value, expiresAt: this.clock.now() + ttlMs });
  }

  get(key: K): V | undefined {
    const e = this.store.get(key);
    if (!e) return undefined;
    if (e.expiresAt <= this.clock.now()) {
      this.store.delete(key);
      return undefined;
    }
    return e.value;
  }

  has(key: K): boolean {
    return this.get(key) !== undefined;
  }

  delete(key: K): boolean {
    return this.store.delete(key);
  }

  /** Remove all expired entries; returns how many were removed. */
  purge(): number {
    const now = this.clock.now();
    let n = 0;
    for (const [k, e] of this.store) {
      if (e.expiresAt <= now) {
        this.store.delete(k);
        n++;
      }
    }
    return n;
  }

  /** Number of live (unexpired) entries. */
  get size(): number {
    this.purge();
    return this.store.size;
  }
}
