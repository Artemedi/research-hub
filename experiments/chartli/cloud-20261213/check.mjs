import assert from 'node:assert/strict';
import { parseChartInput, normalizeData } from './normalize.ts';

// Expected rows are literals, independent of the author's header detection.
const cases = [
  ['decimal', '1 30\n2 40', [[1, 30], [2, 40]]],
  ['header', 'day ms\n1 30\n2 40', [[1, 30], [2, 40]]],
  ['signed', '-1 -0.5\n2 0.25', [[-1, -0.5], [2, 0.25]]],
  ['exponent', '1 3e1\n2 40', [[1, 30], [2, 40]]],
  ['exponent-header', 'day ms\n1 3e1\n2 40', [[1, 30], [2, 40]]],
  ['missing', '1 30\n2', null],
  ['explicit-zero', '1 30\n2 0', [[1, 30], [2, 0]]],
];
const outcomes = [];
for (const [id, input, expected] of cases) {
  const { rows } = parseChartInput(input);
  const { data, min, max } = normalizeData(rows);
  const retained = expected !== null && JSON.stringify(rows) === JSON.stringify(expected);
  outcomes.push({ id, retained, rows, min, max, data });
}
console.log('CHARTLI ' + JSON.stringify(outcomes));
for (const i of [0, 1, 2, 4, 6]) assert.equal(outcomes[i].retained, true);
assert.deepEqual(outcomes[0].data, [[0, 0], [0.75, 1]]);
assert.deepEqual(outcomes[3].rows, [[2, 40]]);
assert.deepEqual(outcomes[5].rows, [[1, 30], [2]]);
assert.deepEqual(outcomes[5].min, [1, 0]);
assert.deepEqual(outcomes[5].data, outcomes[6].data);
console.log('CHARTLI controls=5 observed_row_loss=1 observed_missing_as_zero=1');
