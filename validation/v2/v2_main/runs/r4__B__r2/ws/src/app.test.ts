import test from "node:test";
import assert from "node:assert";
import { AddressInfo } from "node:net";
import { createApp } from "./app";

async function withServer(fn: (base: string) => Promise<void>) {
  const server = createApp().listen(0);
  try {
    await fn(`http://127.0.0.1:${(server.address() as AddressInfo).port}`);
  } finally {
    server.close();
  }
}

const post = (base: string, body: string) =>
  fetch(`${base}/items`, { method: "POST", headers: { "content-type": "application/json" }, body });

test("create and list with defaults, limit and offset", async () => {
  await withServer(async (base) => {
    for (let i = 0; i < 25; i++) {
      const r = await post(base, JSON.stringify({ name: `n${i}` }));
      assert.strictEqual(r.status, 201);
      assert.deepStrictEqual(await r.json(), { id: i + 1 });
    }
    const all = (await (await fetch(`${base}/items`)).json()) as any[];
    assert.strictEqual(all.length, 20);
    assert.strictEqual(all[0].name, "n0");
    const page = (await (await fetch(`${base}/items?limit=3&offset=22`)).json()) as any[];
    assert.deepStrictEqual(page.map((i) => i.name), ["n22", "n23", "n24"]);
  });
});

test("validation errors return 400", async () => {
  await withServer(async (base) => {
    assert.strictEqual((await post(base, "{}")).status, 400);
    assert.strictEqual((await post(base, "{bad")).status, 400);
    assert.strictEqual((await fetch(`${base}/items?limit=-1`)).status, 400);
    assert.strictEqual((await fetch(`${base}/items?offset=abc`)).status, 400);
  });
});
