import { TtlCache, RateLimiter } from "./index";

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function main() {
  console.log("== TTL cache ==");
  const cache = new TtlCache<string>({ defaultTtlMs: 200 });
  cache.set("short", "expires soon");
  cache.set("long", "lives longer", 600);
  console.log("t=0   short:", cache.get("short"), "long:", cache.get("long"));
  await sleep(300);
  console.log("t=300 short:", cache.get("short"), "long:", cache.get("long"));
  await sleep(400);
  console.log("t=700 short:", cache.get("short"), "long:", cache.get("long"));

  console.log("== Rate limiter (capacity 3, 5 tokens/sec) ==");
  const rl = new RateLimiter({ capacity: 3, refillPerSec: 5 });
  const burst = Array.from({ length: 5 }, () => rl.allow("user"));
  console.log("burst of 5:", burst);
  await sleep(450);
  console.log("after 450ms:", rl.allow("user"), rl.allow("user"), rl.allow("user"));
  console.log("other key unaffected:", rl.allow("other"));
}

main();
