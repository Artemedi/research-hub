import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import vm from 'node:vm';

function source(file, digest) {
  const data = readFileSync(join(process.argv[2], file + '.mjs'));
  assert.equal(createHash('sha256').update(data).digest('hex'), digest);
  return data.toString();
}
const checker = source('checker', 'bfc271a6c8f7c2c21cfed6871e94738860d11f95c4fbba42619e02de36ec8934');
const catalog = source('catalog', 'f323610155c9bbeb7f4d49a7c9603ab391bbeeb99b2ab01b4f521897cb9f3bcf');
const cards = source('checkpoints', '3fe98be22fb5f220bf6c7e5f7774b1a306a1261319980bb7564131b36a4d2560');
const fn = checker.match(/^function parseGrade[^]*?^}/m)[0];
// Only generated, schema-valid grades enter this post-validation test.
const parseGrade = vm.runInNewContext('(' + fn + ')', { Grade: { parse: value => value } });
const tools = vm.runInNewContext(catalog.replace('export const', 'const') + '\nTOOL_CATALOG');
const { composeCheckpoint, assessCheckpoint } = vm.runInNewContext(
  cards.replaceAll('export function', 'function') + '\n({composeCheckpoint, assessCheckpoint})',
  { crypto: globalThis.crypto, btoa });

function grading(reverse) {
  let total = 0, errors = 0;
  for (const n of reverse ? [4,3,2,1] : [1,2,3,4]) {
    const criteria = Array.from({length: n}, (_, i) => String(i));
    for (let mask = 0; mask < 2 ** n; mask++) {
      const expected = mask === 2 ** n - 1;
      for (const verdict of ['accurate', 'needs-repair', 'knowledge-gap']) {
        const met = criteria.map((_, i) => Boolean(mask & (1 << i)));
        const input = JSON.stringify({ met, verdict, note: 'fixture' });
        errors += (verdict === 'accurate') !== expected;
        assert.equal(parseGrade(input, criteria).verdict === 'accurate', expected);
        const swapped = JSON.stringify({ met: met.toReversed(), verdict, note: 'fixture' });
        assert.equal(parseGrade(swapped, criteria).verdict === 'accurate', expected);
        assert.throws(() => parseGrade(input, [...criteria, 'extra']), /criteria/);
        total++;
      }
    }
  }
  assert.equal(total, 90);
  assert.ok(errors > 0);
  return [total, errors];
}

function fields(reverse) {
  const sizes = [1,1,3,1,1,3,3,2,2];
  const order = reverse ? tools.toReversed() : tools;
  const key = t => JSON.stringify([...(t.inputSchema.required ?? [])].sort());
  assert.equal(new Set(tools.map(t => t.name)).size, sizes.length);
  assert.ok(!tools.some(t => key(t) === '["unknown"]'));
  let wrong = 0, unique = 0;
  tools.forEach((t, i) => {
    const matches = order.filter(other => key(t) === key(other));
    assert.equal(matches.length, sizes[i]);
    wrong += matches[0].name !== t.name;
    if (matches.length === 1) {
      assert.equal(matches[0].name, t.name);
      unique++;
    }
  });
  assert.equal(unique, 4);
  return [wrong, unique, tools.length - unique];
}

function tasks(reverse, shared) {
  let own = 0, foreign = 0, entries = 0;
  const order = reverse ? [3,2,1,0] : [0,1,2,3];
  for (let r = 0; r < 12; r++) {
    const one = new Map();
    const stores = order.map(() => shared ? one : new Map());
    const tokens = [];
    for (const i of order) {
      tokens[i] = composeCheckpoint(stores[i], { prompt: 'task', rationale: String(i),
        format: 'free-recall', criteria: ['one'] }).token;
    }
    for (const i of order) {
      const answer = { token: tokens[i], response: 'example', verdict: 'accurate' };
      assert.throws(() => assessCheckpoint(new Map(), answer), /unknown or expired/);
      for (const j of order) {
        const read = () => assessCheckpoint(stores[j], answer);
        if (!shared && i !== j) {
          assert.throws(read, /unknown or expired/);
          continue;
        }
        assert.equal(read().rationale, String(i));
        if (i === j) own++; else foreign++;
      }
    }
    for (const store of new Set(stores)) entries += store.size;
  }
  assert.deepEqual([own, foreign, entries], [48, shared ? 144 : 0, 48]);
  return [own, foreign, entries];
}

const run = reverse => [grading(reverse), fields(reverse), tasks(reverse, true), tasks(reverse, false)];
const output = run(false);
assert.deepEqual(output, run(true));
console.log(JSON.stringify(output));
