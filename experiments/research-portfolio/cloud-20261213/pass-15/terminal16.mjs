/** Supply deepseek-harness/packages/subagent/subagent-claude-code/src/run.ts at 70fe47a. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';

const source = readFileSync(process.argv[2], 'utf8');
assert.equal(createHash('sha256').update(source).digest('hex'),
  '55ac03c173fcca9c10af3d007195570cce0399c707728f50011e75e6d02959ad');
const lines = source.split('\n');
const code = [...lines.slice(81,124), ...lines.slice(203,259)].join('\n');
const js = stripTypeScriptTypes(code, {mode:'transform'});
const {consumeClaudeQuery} = await import('data:text/javascript;base64,'+Buffer.from(js).toString('base64'));
const success = result => ({type:'result', subtype:'success', is_error:false, result});
const exhausted = {type:'result', subtype:'error_max_budget_usd', errors:[]};

async function inspect(messages) {
  let count = 0;
  try {
    const value = await consumeClaudeQuery(messages, undefined, () => count++);
    return {count, completed:value.stopReason === 'completed', answer:value.output[0].text};
  } catch (error) {
    if (!error.facts && error.message !== 'interrupted') throw error;
    return {count, completed:false, category:error.facts?.category ?? error.message};
  }
}
function accepts(arm, observation, expected) {
  return observation.completed && (arm === 'A' ||
    (observation.count === 1 && observation.answer === expected));
}
async function* interrupted() {
  yield success('expected');
  throw new Error('interrupted');
}
assert.equal((await inspect([])).category, 'missing-result');
assert.equal((await inspect([success('  ')])).category, 'invalid-success');
assert.equal((await inspect(interrupted())).category, 'interrupted');
const duplicate = await inspect([success('other'), success('expected')]);
assert.equal(duplicate.count, 2);
assert.equal(accepts('A', duplicate, 'expected'), true);
assert.equal(accepts('B', duplicate, 'expected'), false);

for (const order of ['AB', 'BA']) {
  for (const blocked of [false, true]) {
    for (const arm of order) {
      let valid = 0, errors = 0, budget = 0;
      for (let i=0; i<12; i++) {
        const expected = blocked ? 'missing observation '+i : String(2*i);
        const cases = blocked ? [success(expected), success('missing other'), exhausted]
                              : [success(expected), success(String(2*i+1)), success('no answer')];
        for (const [j, message] of cases.entries()) {
          const outcome = await inspect([message]);
          budget += Number(outcome.category === 'error_max_budget_usd');
          if (accepts(arm, outcome, expected)) {
            if (j === 0) valid++;
            else errors++;
          }
        }
      }
      console.log(order, blocked, arm, valid, errors, budget);
      assert.equal(valid, 12);
      assert.equal(errors, arm === 'B' ? 0 : blocked ? 12 : 24);
      assert.equal(budget, blocked ? 12 : 0);
    }
  }
}
