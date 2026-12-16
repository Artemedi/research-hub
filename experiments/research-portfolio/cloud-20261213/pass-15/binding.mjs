import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { collectSession } from './collector.ts';

const digest = value => createHash('sha256').update(value).digest('hex');
const source = readFileSync(process.argv[2], 'utf8');
assert.equal(digest(source), 'd960d1ae698ea901001ff52132f707f9ecdf23e3a29ce4118388090a99a0ec2d');
const sections = source.split(/(?=^## )/m).slice(1, 7);
assert.equal(sections.length, 6);
const canonical = x => JSON.stringify(x, (_, v) =>
  v && typeof v === 'object' && !Array.isArray(v)
    ? Object.fromEntries(Object.keys(v).sort().map(k => [k, v[k]])) : v);

function compare(groups, summary, labels) {
  for (const order of ['AB', 'BA']) {
    const errors = {A: 0, B: 0};
    for (const arm of order) {
      const key = x => digest(canonical(summary(x))) + (arm === 'B' ? digest(canonical(x)) : '');
      for (const group of groups) {
        assert.equal(group.length, labels.length);
        const ref = key(group[0]);
        for (const [i, x] of group.entries()) {
          const match = key(x) === ref;
          if (arm === 'B' || labels[i]) assert.equal(match, labels[i]);
          errors[arm] += Number(match && !labels[i]);
        }
      }
    }
    assert(errors.B < errors.A);
    console.log(order, groups.length * labels.length, errors);
  }
}

compare(sections.map((s, i) => [
  sections, sections.with(i, s.trimEnd() + '!\n\n'),
  sections.toSpliced(i, 1), sections.toSpliced(i, 0, s),
]), arr => arr.map(x => x.split('\n')[0]), [true, false, false, false]);

compare(Array.from({length: 12}, (_, i) => {
  const [a,b,c] = [...'abc'].map((toolName, j) => ({
    type: 'tool_use', tool: 'claude', sessionId: String(i), toolName, timestamp: i*1000 + j*10,
  }));
  return [[a,b,c], [a,c,b], [a,c], [a,b,b,c], [a,{...b,timestamp:b.timestamp+1},c]];
}), rows => collectSession(rows[0].sessionId, rows), [true, false, false, false, false]);
