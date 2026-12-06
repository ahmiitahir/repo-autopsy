const test = require("node:test");
const assert = require("node:assert");
const { createApp } = require("../dist/app");

const PNG = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
const JPEG = [0xff, 0xd8, 0xff, 0xe0];
const image = (head, size = 64) => {
  const b = Buffer.alloc(size, 1);
  Buffer.from(head).copy(b);
  return b;
};

test("upload service", async (t) => {
  const server = createApp().listen(0);
  t.after(() => server.close());
  await new Promise((r) => server.once("listening", r));
  const base = `http://127.0.0.1:${server.address().port}`;

  const upload = (data, field = "file", name = "a.png") => {
    const form = new FormData();
    form.append(field, new Blob([data]), name);
    return fetch(`${base}/upload`, { method: "POST", body: form });
  };

  for (const [label, head, type] of [["PNG", PNG, "image/png"], ["JPEG", JPEG, "image/jpeg"]]) {
    await t.test(`round-trips ${label}`, async () => {
      const data = image(head);
      const res = await upload(data);
      assert.strictEqual(res.status, 201);
      const body = await res.json();
      assert.strictEqual(body.filename, "a.png");
      const got = await fetch(`${base}/files/${body.id}`);
      assert.strictEqual(got.status, 200);
      assert.strictEqual(got.headers.get("content-type"), type);
      assert.deepStrictEqual(Buffer.from(await got.arrayBuffer()), data);
    });
  }

  await t.test("size limit is 1 MB inclusive", async () => {
    assert.strictEqual((await upload(image(PNG, 1024 * 1024))).status, 201);
    assert.strictEqual((await upload(image(PNG, 1024 * 1024 + 1))).status, 413);
  });

  await t.test("rejects bad requests", async () => {
    assert.strictEqual((await upload(Buffer.from("<script></script>"))).status, 415);
    assert.strictEqual((await upload(Buffer.alloc(0))).status, 415);
    assert.strictEqual((await upload(image(PNG), "other")).status, 400);
    const json = await fetch(`${base}/upload`, {
      method: "POST", headers: { "content-type": "application/json" }, body: "{}",
    });
    assert.strictEqual(json.status, 400);
    for (const type of ["multipart/form-data", "multipart/form-data; boundary=x"]) {
      const bad = await fetch(`${base}/upload`, {
        method: "POST", headers: { "content-type": type }, body: "--x\r\ngarbage",
      });
      assert.strictEqual(bad.status, 400);
    }
    assert.strictEqual((await fetch(`${base}/files/nope`)).status, 404);
  });
});
