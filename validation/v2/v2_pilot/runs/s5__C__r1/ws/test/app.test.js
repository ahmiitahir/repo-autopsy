const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { createApp } = require("../dist/app");

const PNG = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
const JPEG = [0xff, 0xd8, 0xff, 0xe0];
const image = (head, size = 64) => Buffer.concat([Buffer.from(head)], size);
// Buffer.concat with a total length zero-pads the remainder.

let server, base, dir;
test.before(async () => {
  dir = fs.mkdtempSync(path.join(os.tmpdir(), "uploads-"));
  server = createApp(dir).listen(0);
  await new Promise((r) => server.once("listening", r));
  base = `http://127.0.0.1:${server.address().port}`;
});
test.after(() => {
  server.close();
  fs.rmSync(dir, { recursive: true, force: true });
});

function upload(data, name = "a.png", field = "file") {
  const form = new FormData();
  form.append(field, new Blob([data], { type: "image/png" }), name);
  return fetch(`${base}/upload`, { method: "POST", body: form });
}

for (const [label, head, mime, name] of [
  ["PNG", PNG, "image/png", "a.png"],
  ["JPEG", JPEG, "image/jpeg", "photo é.jpg"],
]) {
  test(`${label} round trip`, async () => {
    const data = image(head);
    const res = await upload(data, name);
    assert.equal(res.status, 201);
    const body = await res.json();
    assert.equal(body.filename, name);
    const got = await fetch(`${base}/files/${body.id}`);
    assert.equal(got.status, 200);
    assert.equal(got.headers.get("content-type"), mime);
    assert.deepEqual(Buffer.from(await got.arrayBuffer()), data);
  });
}

test("size limit: 1 MB accepted, one byte more rejected", async () => {
  assert.equal((await upload(image(PNG, 1048576))).status, 201);
  assert.equal((await upload(image(PNG, 1048577))).status, 413);
});

test("non-image content is rejected despite name and type", async () => {
  assert.equal((await upload(Buffer.from("GIF89a..."))).status, 415);
  assert.equal((await upload(Buffer.alloc(0))).status, 415);
});

test("bad requests", async () => {
  assert.equal((await upload(image(PNG), "a.png", "other")).status, 400);
  const json = await fetch(`${base}/upload`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: "{}",
  });
  assert.equal(json.status, 400);
  for (const type of ["multipart/form-data", "multipart/form-data; boundary=x"]) {
    const res = await fetch(`${base}/upload`, {
      method: "POST",
      headers: { "content-type": type },
      body: "--x\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a\"\r\n\r\nabc",
    });
    assert.equal(res.status, 400, type);
  }
});

test("unknown and traversal ids give 404", async () => {
  for (const id of ["nope", "..%2Fpackage.json", "__proto__"]) {
    assert.equal((await fetch(`${base}/files/${id}`)).status, 404);
  }
});
