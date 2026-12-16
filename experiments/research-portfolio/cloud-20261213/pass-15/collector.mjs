// Inputs are tool events only. No prompts, token events, actions or hooks.
import assert from 'node:assert/strict';
import { isDeepStrictEqual } from 'node:util';
import { collectSession } from './collector.ts';

const orders = ['abc', 'bac', 'acb', 'bca', 'cab', 'cba'];
const bytes = x => Buffer.byteLength(JSON.stringify(x));
for (const reverse of [false, true]) {
  const groups = Array.from({length: 12}, (_, i) => i);
  if (reverse) groups.reverse();
  let flag = 0, complete = 0, same = 0, correct = 0, extra = 0, size = 0;
  for (const i of groups) {
    const id = 'session-' + i;
    const event = (toolName, timestamp) => ({
      type: 'tool_use', tool: 'claude', sessionId: id, toolName, timestamp: 1000*i + timestamp,
    });
    const trace = order => [...order].map(event);
    const good = trace('abc');
    const foreign = {...good[1], sessionId: 'other'};
    assert.equal(collectSession('missing', good), null);
    const ref = collectSession(id, good);
    const cases = [good, [good[0], good[2]], [good[0], foreign, good[2]], [...good, good[1]]];
    for (const rows of reverse ? cases.toReversed() : cases) {
      const summary = collectSession(id, rows);
      const full = summary.toolTotal === 3 && ['a','b','c'].every(t => summary.toolCounts[t] === 1);
      assert.equal(full, rows === good);
      flag += Number(summary.valuable);
      complete += Number(full);
    }
    for (const order of reverse ? orders.toReversed() : orders) {
      const events = trace(order);
      const summary = collectSession(id, events);
      assert.deepEqual(collectSession(id, [foreign, ...events]), summary);
      const match = isDeepStrictEqual(summary, ref);
      const names = events.map(e => e.toolName);
      const accept = match && ['a','b'].every(t => names.indexOf(t) < names.indexOf('c'));
      assert.equal(accept, order === 'abc' || order === 'bac');
      same += Number(match);
      correct += Number(accept);
      size += bytes(summary);
      extra += bytes(events);
    }
  }
  console.log('EVIDENCE COLLECTOR', reverse, {flag, complete, same, correct, size, extra});
  assert.deepEqual([flag, complete, same, correct], [24, 12, 72, 24]);
}
