const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");
const { createApp } = require("../dist/app");

const PNG = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 1, 2, 3]);
const JPEG = Buffer.from([0xff, 0xd8, 0xff, 0xe0, 1, 2, 3]);
const MB = 1024 * 1024;

let server;
let base;
let directory;

test.before(async () => {
  directory = await fs.mkdtemp(path.join(os.tmpdir(), "uploads-"));
  server = createApp(directory).listen(0);
  base = `http://127.0.0.1:${server.address().port}`;
});

test.after(async () => {
  server.close();
  await fs.rm(directory, { recursive: true, force: true });
});

function upload(data, { name = "a.png", field = "file", count = 1 } = {}) {
  const body = new FormData();
  for (let i = 0; i < count; i++) body.append(field, new Blob([data]), name);
  return fetch(`${base}/upload`, { method: "POST", body });
}

const sized = (length) => Buffer.concat([PNG, Buffer.alloc(length - PNG.length)]);

for (const [data, name, type] of [[PNG, "é.png", "image/png"], [JPEG, "b.jpg", "image/jpeg"]]) {
  test(`stores and returns ${type}`, async () => {
    const created = await upload(data, { name });
    assert.strictEqual(created.status, 201);
    const { id, filename } = await created.json();
    assert.strictEqual(filename, name);
    const fetched = await fetch(`${base}/files/${id}`);
    assert.strictEqual(fetched.status, 200);
    assert.strictEqual(fetched.headers.get("content-type"), type);
    assert.deepStrictEqual(Buffer.from(await fetched.arrayBuffer()), data);
  });
}

test("a path in the filename does not affect where the file is written", async () => {
  const response = await upload(PNG, { name: "../../evil.png" });
  assert.strictEqual(response.status, 201);
  const { id } = await response.json();
  assert.ok((await fs.readdir(directory)).includes(`${id}.png`));
});

test("enforces the 1 MB limit", async () => {
  assert.strictEqual((await upload(sized(MB))).status, 201);
  assert.strictEqual((await upload(sized(MB + 1))).status, 413);
});

test("rejects other content, even when named .png", async () => {
  assert.strictEqual((await upload(Buffer.from("GIF89a"))).status, 415);
  assert.strictEqual((await upload(Buffer.alloc(0))).status, 415);
});

test("rejects a missing, misnamed or repeated file", async () => {
  assert.strictEqual((await upload(PNG, { count: 0 })).status, 400);
  assert.strictEqual((await upload(PNG, { field: "other" })).status, 400);
  assert.strictEqual((await upload(PNG, { count: 2 })).status, 400);
});

test("rejects malformed multipart bodies", async () => {
  for (const type of ["multipart/form-data", "multipart/form-data; boundary=x"]) {
    const response = await fetch(`${base}/upload`, {
      method: "POST",
      headers: { "content-type": type },
      body: "--x\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a\"\r\n\r\ncut",
    });
    assert.strictEqual(response.status, 400);
  }
});

test("unknown ids return 404", async () => {
  assert.strictEqual((await fetch(`${base}/files/nope`)).status, 404);
  assert.strictEqual((await fetch(`${base}/files/..%2Fpackage.json`)).status, 404);
});
