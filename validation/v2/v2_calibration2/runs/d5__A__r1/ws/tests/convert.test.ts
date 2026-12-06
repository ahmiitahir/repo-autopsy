import test from 'node:test';
import assert from 'node:assert/strict';
import { convert, defaultPipeline } from '../src/index';
import { parseBlocks } from '../src/parsing/blockParser';

test('pipeline has four named stages', () => {
  assert.deepEqual(defaultPipeline.stageNames, ['parse', 'inline', 'block', 'render']);
});

test('headings get unique ids', () => {
  const out = convert('# Hi there\n\n# Hi there');
  assert.match(out, /<h1 id="hi-there">/);
  assert.match(out, /<h1 id="hi-there-1">/);
});

test('lists, nesting and ordered start', () => {
  const out = convert('- a\n  - b\n- c\n\n3. x\n4. y');
  assert.equal(
    out,
    '<ul>\n<li>a\n<ul>\n<li>b</li>\n</ul>\n</li>\n<li>c</li>\n</ul>\n<ol start="3">\n<li>x</li>\n<li>y</li>\n</ol>\n',
  );
});

test('blockquote, hr and fenced code', () => {
  const out = convert('> *q*\n\n---\n\n```js\n1 < 2\n```');
  assert.equal(out, '<blockquote>\n<p><em>q</em></p>\n</blockquote>\n<hr>\n<pre><code class="language-js">1 &lt; 2\n</code></pre>\n');
});

test('parser leaves inline text raw', () => {
  assert.deepEqual(parseBlocks('hello *x*'), [{ type: 'paragraph', content: 'hello *x*' }]);
});
