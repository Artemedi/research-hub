import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';

const source = readFileSync(process.argv[2], 'utf8');
assert.equal(createHash('sha256').update(source).digest('hex'),
  '4b1e2f501e78c5346b5325783ca31fb5074e40563211f3a736264a827b5ec435');
const db = new DatabaseSync(':memory:');
db.exec(`
  CREATE TABLE routingRequests(correlationId TEXT PRIMARY KEY, logicalRequestId TEXT UNIQUE,
    createdAt, completedAt, status, effectiveProvider, effectiveModel, allowedCandidates);
  CREATE TABLE routingAttempts(id TEXT PRIMARY KEY, logicalRequestId, correlationId, attemptIndex,
    provider, model, connectionId, status, startedAt, completedAt, httpStatus, effective DEFAULT 0);
`);
const adapter = {
  run: (sql, args) => db.prepare(sql).run(...args),
  get: (sql, args) => db.prepare(sql).get(...args),
  all: (sql, args) => db.prepare(sql).all(...args),
  transaction(fn) {
    db.exec('BEGIN');
    try { fn(); db.exec('COMMIT'); }
    catch (err) { db.exec('ROLLBACK'); throw err; }
  },
};
const code = `import crypto from 'node:crypto';
const stringifyJson = JSON.stringify, parseJson = JSON.parse;
export let getAdapter;
export function bind(value) { getAdapter = () => value; }
` + source.split('\n').slice(3).join('\n');
const api = await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
api.bind(adapter);
const candidates = ['a','b'].map(model => ({provider:'p',model}));
async function trace(correlationId) {
  const request = await api.beginRoutingRequest({correlationId, allowedCandidates:candidates});
  const first = await api.beginRoutingAttempt({...request,...candidates[0],attemptIndex:1});
  await api.finishRoutingAttempt(first.id, {status:'error',httpStatus:503});
  const second = await api.beginRoutingAttempt({...request,...candidates[1],attemptIndex:2});
  await api.finishRoutingAttempt(second.id, {status:'success',httpStatus:200});
  await api.finishRoutingRequest(request.logicalRequestId, {
    status:'success',effectiveProvider:'p',effectiveModel:'b',effectiveAttemptId:second.id,
  });
  const result = await api.getRoutingEvidenceByCorrelation(correlationId);
  assert.equal(result.logicalRequestId, request.logicalRequestId);
  assert.deepEqual(result.attempts.map(t=>[t.model,t.httpStatus,t.effective]), [['a',503,false],['b',200,true]]);
  return result;
}

assert.equal(await api.getRoutingEvidenceByCorrelation('missing'),null);
const probe = await trace('probe');
await assert.rejects(api.beginRoutingRequest({correlationId:'probe'}),api.RoutingCorrelationConflictError);
await assert.rejects(api.beginRoutingAttempt({...probe, correlationId:'wrong', attemptIndex:3}),
  {code:'ROUTING_EVIDENCE_FAILURE'});
assert.equal((await api.getRoutingEvidenceByCorrelation('probe')).attempts.length,2);

const ledger = [];
for (let i=0; i<12; i++) {
  for (const blocked of [false, true]) {
    const expected = blocked ? 'missing-'+i : String(2*i);
    const responses = blocked ? [
      ['model','abstain',expected], ['model','abstain','wrong'], ['environment','abstain',expected],
    ] : [
      ['model','answer',expected], ['model','abstain','missing'], ['model','answer',String(2*i+1)],
    ];
    for (const [j, [author, kind, value]] of responses.entries()) {
      const result = await trace('case-'+ledger.length);
      ledger.push({result, author, kind, value, blocked, expected, valid:j===0});
    }
  }
}
const projections = new Set(ledger.map(({result:r})=>JSON.stringify([
  r.status,r.effectiveProvider,r.effectiveModel,r.allowedCandidates,
  r.attempts.map(t=>[t.attemptIndex,t.provider,t.model,t.connectionId,t.status,t.httpStatus,t.effective]),
])));
assert.equal(projections.size,1);
for (const order of ['AB','BA']) {
  for (const blocked of [false,true]) {
    for (const arm of order) {
      const group = ledger.filter(row=>row.blocked===blocked);
      if (order === 'BA') group.reverse();
      const accepted = group.filter(r=>r.result.status==='success' && (arm==='A' ||
        (r.author==='model' && r.kind===(r.blocked?'abstain':'answer') && r.value===r.expected)));
      assert.equal(accepted.filter(r=>r.valid).length,12);
      assert.equal(accepted.length,arm==='A'?36:12);
      console.log(order,blocked,arm,accepted.length,accepted.length-12);
    }
  }
}
db.close();
