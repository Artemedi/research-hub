import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { isDeepStrictEqual } from 'node:util';

const sources = process.argv.slice(2).map(p => readFileSync(p, 'utf8'));
assert.deepEqual(sources.map(x => createHash('sha256').update(x).digest('hex')), [
  '5fb8f4d0c045ad427c310f8d20cdf93ff8cf60d1cc7655cd08891b3053e51023',
  '138d6d6c2fb5620b9a2c7b6926a473309645d83dac7a37e3c96eb9475e1c4aa8',
  'ffe23c9e31bc64020abc9a9e8ba880f7dfc5a393ad1e3fcc59617804c71a4c3a',
  'c8b667e637b25440f253f0e3e52c518a5df452706d31762d4ad509b2e6a72b7f',
]);
const [migration, catalog, metadata, paths] = sources;
const code = "import path from 'node:path';\n" +
  paths.match(/export function assertSafeSegment[^]*?^}/m)[0] + '\n' +
  metadata.slice(metadata.indexOf('\n'));
const { validateSkillMetadata, SKILL_SCOPES } = await import(
  'data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(code)).toString('base64'));
const fields = [...migration.split('\n').find(x => x.startsWith('| `l1_records`'))
  .matchAll(/`(\w+)`/g)].slice(1).map(m => m[1]);
assert.deepEqual(fields, ['team_id','task_id','user_id','agent_id','version']);
const proposals = Array.from({length: 16}, (_, id) => ({
  id, ...Object.fromEntries(fields.map((f, j) => [f, id*10+j])),
}));
const cases = proposals.flatMap(p => {
  const edits = fields.map(f => ({...p, [f]: p[f]+1}));
  return p.id % 2 ? [...edits, p, p] : [p, ...edits, p];
});
const names = [...catalog.matchAll(/^\| `([^`]+)`/gm)].map(m => m[1]);
assert.equal(new Set(names).size, 17);
assert.equal(SKILL_SCOPES.length, 4);

for (const order of ['AB', 'BA']) {
  for (const arm of order) {
    const ledger = [], applied = new Set();
    const start = performance.now();
    for (const event of cases) {
      const proposed = proposals[event.id];
      if (!proposed || (arm === 'B' &&
          (!isDeepStrictEqual(proposed, event) || applied.has(event.id)))) continue;
      ledger.push(event);
      applied.add(event.id);
    }
    const elapsed = performance.now() - start;
    assert.equal(ledger.length, arm === 'A' ? 112 : 16);
    if (arm === 'B') assert.deepEqual(ledger, proposals);
    console.log('proposal', order, arm, ledger.length, elapsed.toFixed(3));
  }
}

for (const source of ['catalog', 'metadata']) {
  const grants = (source === 'catalog' ? names : SKILL_SCOPES).map((value, i) => ({
    id: source === 'catalog' ? value : 'sample'+i,
    scope: source === 'catalog' ? 'project' : value,
    version: 1, sourceProjectId: 'origin', recipient: 'destination',
  }));
  for (const order of ['AB', 'BA']) {
    for (const arm of order) {
      const ledger = [];
      for (const grant of grants) {
        for (const event of [grant, {...grant, recipient:'other'}, {...grant, version:2},
                             {...grant, sourceProjectId:'other'}]) {
          const {recipient, ...object} = event;
          const valid = source === 'catalog' ? names.includes(object.id) : !!validateSkillMetadata(object);
          if (valid && (arm === 'A' || isDeepStrictEqual(event, grant))) ledger.push(event);
        }
      }
      if (arm === 'B') assert.deepEqual(ledger, grants);
      else assert.equal(ledger.length, grants.length*4);
      console.log(source, order, arm, ledger.length - grants.length);
    }
  }
}
