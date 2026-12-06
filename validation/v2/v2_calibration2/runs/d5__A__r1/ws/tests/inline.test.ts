import test from 'node:test';
import assert from 'node:assert/strict';
import { parseInline } from '../src/inline/inlineParser';
import { renderInline } from '../src/render/inlineRenderer';

const html = (s: string) => renderInline(parseInline(s));

test('emphasis and strong', () => {
  assert.equal(html('a *b* **c**'), 'a <em>b</em> <strong>c</strong>');
  assert.equal(html('snake_case_name'), 'snake_case_name');
});

test('code spans are not formatted', () => {
  assert.equal(html('`*x*` & y'), '<code>*x*</code> &amp; y');
});

test('links, images and unsafe urls', () => {
  assert.equal(html('[a *b*](http://x)'), '<a href="http://x">a <em>b</em></a>');
  assert.equal(html('![alt](i.png)'), '<img src="i.png" alt="alt">');
  assert.equal(html('[x](javascript:alert(1))'), '<a href="#">x</a>');
});

test('escapes', () => {
  assert.equal(html('\\*no\\*'), '*no*');
  assert.equal(html('<b>'), '&lt;b&gt;');
});
