// Arguments: optimization-record.ts, collector.ts as in binding.mjs, dashboard-collector.ts lines 1261–1274.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { stripTypeScriptTypes } from 'node:module';

function pinned(index, hash) {
  const data = readFileSync(process.argv[index]);
  assert.equal(createHash('sha256').update(data).digest('hex'), hash);
  return data.toString();
}
const source = pinned(2, '0a65468b45d8b788fde8459f797386f2f4f3d4a99f14baf50dfb09e55e5819fd');
const collector = pinned(3, 'c00792bce791d751404065dc380d398397c6c33c6cf60e5a6b7b985e06130b59');
const latest = pinned(4, '3446f9a3248b11a973351f5b243cad19be17ba0f8d6db6ac93e86de9f07b89dd');
const code = [source.split('\n').slice(322,345).join('\n'), latest, collector].join('\n');
const {decideOptimizationRecord: decide, aggregateSessionMetrics: aggregate} =
  await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(code)).toString('base64'));

for (const order of ['AB', 'BA']) {
  const logs = {A: new Set(), B: new Set()};
  for (let i = 1; i <= 12; i++) {
    const record = {state:'candidate', id:i, evaluation:{baselineScore:8, candidateScore:8}, promotion:{minimumGain:1}};
    const reject = {state:'rejected', reason:'missing'};
    assert.throws(() => decide(record, {...reject, reason:' '}), /non-empty/);
    assert.throws(() => decide(record, {...reject, state:'accepted'}), /below/);
    assert.throws(() => decide(decide(record, reject), reject), /already/);
    for (const reason of ['missing','budget']) {
      const decision = {...reject, reason};
      for (const arm of order) {
        const result = decide(record, decision);
        assert.equal(result.state, 'rejected');
        logs[arm].add(JSON.stringify(arm === 'A' ? result : {result, decision}));
      }
    }
  }
  assert.equal(logs.A.size, 12);
  assert.equal(logs.B.size, 24);
  console.log(order, 'distinct decisions', logs.A.size, logs.B.size);
}

const stop = (sessionId, second, input) => ({
  type:'stop', sessionId, timestamp:new Date(second * 1000).toISOString(),
  tokenScope:'session', tokens:{input, output:0, cacheRead:0, cacheCreation:0},
});
const total = rows => aggregate(rows).get('own').tokens.input;
function delta(rows) {
  const own = rows.filter(r => r.sessionId === 'own').sort((a,b) => a.timestamp.localeCompare(b.timestamp));
  return own.length === 2 ? total(rows) - total([own[0]]) : null;
}
for (const order of ['AB','BA']) {
  const hits = {A:0, B:0};
  for (let i = 1; i <= 12; i++) {
    for (const [first, second] of [[i,100-i], [i+20,80-i]]) {
      const rows = [stop('own',1,first), stop('foreign',3,999), stop('own',2,first+second)];
      if (order === 'BA') rows.reverse();
      assert.equal(total(rows),100);
      assert.equal(delta(rows.filter(r => r.sessionId === 'own')),second);
      assert.equal(delta(rows.filter(r => r.tokens.input !== first)),null);
      for (const arm of order) hits[arm] += Number((arm === 'A' ? total(rows) : delta(rows)) === second);
    }
  }
  assert.deepEqual(hits, {A:0, B:24});
  console.log(order, 'exact second attempt', hits);
}
