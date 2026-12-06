import { test } from "node:test";
import assert from "node:assert";
import { AddressInfo } from "node:net";
import { createApp } from "./app";

async function withServer(fn: (base: string) => Promise<void>) {
  const server = createApp().listen(0);
  try { await fn(`http://127.0.0.1:${(server.address() as AddressInfo).port}`); }
  finally { server.close(); }
}
const post = (base: string, body: string) =>
  fetch(`${base}/items`, { method: "POST", headers: { "content-type": "application/json" }, body });

test("create and list with defaults, limit and offset", async () => {
  await withServer(async (base) => {
    for (let i = 1; i <= 25; i++) {
      const r = await post(base, JSON.stringify({ name: `n${i}` }));
      assert.equal(r.status, 201);
      assert.deepEqual(await r.json(), { id: i });
    }
    const all = await (await fetch(`${base}/items`)).json() as any[];
    assert.equal(all.length, 20);
    assert.equal(all[0].name, "n1");
    const page = await (await fetch(`${base}/items?limit=3&offset=22`)).json() as any[];
    assert.deepEqual(page.map((i) => i.name), ["n23", "n24", "n25"]);
  });
});

test("validation errors return 400", async () => {
  await withServer(async (base) => {
    assert.equal((await post(base, "{}")).status, 400);
    assert.equal((await post(base, "{bad")).status, 400);
    assert.equal((await fetch(`${base}/items?limit=-1`)).status, 400);
    assert.equal((await fetch(`${base}/items?offset=x`)).status, 400);
  });
});
