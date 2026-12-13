import assert from 'node:assert/strict';
import { normalizeData, parseChartInput } from './normalize.ts';

// SYNTHETIC two-column report, both fields required. Never infer a header.
function prepare(table) {
  const rows = table.split('\n').map(line => {
    const cells = line.trim().split(/\s+/);
    if (cells.length !== 2 || cells.some(s => !/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(s))) {
      throw new Error('schema');
    }
    const numbers = cells.map(Number);
    if (numbers.some(n => !Number.isFinite(n) || Math.abs(n) > Number.MAX_SAFE_INTEGER)) {
      throw new Error('range');
    }
    return numbers;
  });
  return ['position value', ...rows.map(r => r.join(' '))].join('\n');
}

const controls = [
  ['1 3e1\n2 40', [[1, 30], [2, 40]]],
  ['1 30\n2 0', [[1, 30], [2, 0]]],
  ['1 -2.5\n2 +1e-7', [[1, -2.5], [2, 1e-7]]],
];
const invalid = ['1 30\n2', '1 30\n2 0 1', '1 NaN', '2 1e309', '1 9007199254740993', '1 2\n\n3 4'];
for (const table of invalid) assert.throws(() => prepare(table), /schema|range/);
for (const [table, expected] of controls) {
  const parsed = parseChartInput(prepare(table));
  assert.deepEqual(parsed.rows, expected);
  const result = normalizeData(parsed.rows);
  assert.deepEqual(result.raw, expected);
  assert.deepEqual(result.min, [1, Math.min(expected[0][1], expected[1][1])]);
  assert.deepEqual(result.max, [2, Math.max(expected[0][1], expected[1][1])]);
}
console.log('EVIDENCE Chartli synthetic retained=3 rejected=6');
