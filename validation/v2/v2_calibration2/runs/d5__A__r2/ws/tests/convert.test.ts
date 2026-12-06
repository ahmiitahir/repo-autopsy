import { test } from "node:test";
import assert from "node:assert/strict";
import { markdownToHtml } from "../src/index";
import { parseInline } from "../src/inline/inline-parser";
import { parseBlocks } from "../src/parsing/block-parser";

test("headings get ids, duplicates are deduped", () => {
  const html = markdownToHtml("# Hi there\n\n# Hi there");
  assert.match(html, /<h1 id="hi-there">Hi there<\/h1>/);
  assert.match(html, /<h1 id="hi-there-1">/);
});

test("inline formatting", () => {
  assert.equal(markdownToHtml("a **b** *c* `d`"), "<p>a <strong>b</strong> <em>c</em> <code>d</code></p>\n");
});

test("escapes html and blocks javascript urls", () => {
  const html = markdownToHtml("<b>x</b> [y](javascript:alert(1))");
  assert.ok(html.includes("&lt;b&gt;"));
  assert.ok(html.includes('href="#"'));
});

test("ordered list start and code fence", () => {
  assert.match(markdownToHtml("3. a\n4. b"), /<ol start="3">/);
  assert.match(markdownToHtml("```js\n<x>\n```"), /<pre><code class="language-js">&lt;x&gt;<\/code><\/pre>/);
});

test("block parser and inline parser units", () => {
  assert.deepEqual(parseBlocks("> hi").map((b) => b.type), ["quote"]);
  assert.deepEqual(parseInline("*a*"), [{ type: "em", children: [{ type: "text", value: "a" }] }]);
});
