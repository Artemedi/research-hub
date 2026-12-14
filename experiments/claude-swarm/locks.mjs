import assert from 'node:assert/strict';
import { TaskLockManager } from './workers/lock-manager.ts';

for (let seed = 0; seed < 12; seed++) {
  for (const rollback of [false, true]) {
    const root = '/tmp/run-' + seed + '-' + Number(rollback);
    const first = new TaskLockManager(root);
    const second = new TaskLockManager(root);
    const [x, y] = ['left', 'right'].map(s => s + seed + '.txt');
    assert.deepEqual(first.claimFiles('one', [x], 'alpha'), {claimed: [x], conflicts: []});
    const result = second.claimFiles('two', seed % 2 ? [x, y] : [y, x], 'beta');
    assert.deepEqual(result, {claimed: [y], conflicts: [{file: x, heldBy: 'one'}]});
    if (rollback && result.conflicts.length) assert.equal(second.releaseAll('two'), 1);
    const reopened = new TaskLockManager(root);
    assert.deepEqual(reopened.listLocks().map(item => item.path).sort(), rollback ? [x] : [x, y]);
    assert.equal(first.releaseAll('one'), 1);
    assert.equal(first.releaseAll('one'), 0);
    assert.equal(second.releaseAll('two'), rollback ? 0 : 1);
    assert.deepEqual(reopened.listLocks(), []);
  }
}
console.log('EVIDENCE LOCKS partial=12 after_cleanup=0 retained_owner=12');
