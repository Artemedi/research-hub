import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const [modulePath, first, second] = process.argv.slice(2);
function checked(path, expected) {
  const bytes = readFileSync(path);
  assert.equal(createHash('sha256').update(bytes).digest('hex'), expected);
  return bytes.toString();
}
checked(modulePath, '98adfcf1ebb0aa7793c194b1eb5e8e484004c52288fad0a692bee6c21503a438');
const { parseData, normalizeData } = await import(pathToFileURL(modulePath));
const missing = checked(first, '4264ff1223171addc17db2b1c6519b718f482a2d67277745229a27ca1a99c83a');
const done = checked(second, 'e640dd8e455a4ef6c60c81793143dabd402254a96b8052722d058ff71c562b51');
const [, left, size] = missing.match(/(\d+) из (\d+) строк не переведены/);
const [, translated, total] = done.match(/(\d+) из (\d+) переведено/);
const pairs = [[+size, +left], [+total, total - translated]];
assert.deepEqual(pairs, [[5795, 17], [2453, 0]]);

function direct(text) {
  return normalizeData(parseData(text)).raw;
}

function check(read) {
  let errors = 0;
  for (const rows of [pairs, pairs.toReversed()]) {
    const [a, b] = rows.map(r => r.join(' '));
    for (const input of [a + '\n' + b, rows.map(r => r.map(x => x.toExponential()).join(' ')).join('\n')]) {
      try { assert.deepEqual(read(input), rows); } catch { errors++; }
    }
    for (const last of [rows[1][0], b + ' 1', '2 NaN', '2 -1', '2 3']) {
      if (read(a + '\n' + last) !== null) errors++;
    }
  }
  return errors;
}
console.log('direct errors', check(direct));
function guarded(text) {
  const values = [];
  for (const line of text.split('\n')) {
    const cells = line.trim().split(/\s+/);
    if (cells.length !== 2 || !cells.every(v => /^\d+(?:\.\d+)?(?:e[+-]?\d+)?$/i.test(v))) return null;
    const [n, rest] = cells.map(Number);
    if (!Number.isSafeInteger(n) || !Number.isSafeInteger(rest) || n < 1 || rest > n) return null;
    values.push([n, rest].join(' '));
  }
  return direct(values.join('\n'));
}
assert.equal(check(direct), 12);
assert.equal(check(guarded), 0);
console.log('guarded errors', check(guarded));
