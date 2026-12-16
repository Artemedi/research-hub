"""Supply directory of <short-sha>.json metadata snapshots. Never print identities."""
from pathlib import Path
import json
import sys

groups = ('items', 'failures', 'dead')


def assess(report):
    counter = report['summary']
    ids = [v for k in groups for v in report[k]]
    if not ids or len(ids) != len(set(ids)) or len(ids) != counter['total']:
        return None
    if counter['skipped'] or any(len(report[k]) != counter[key] for k, key in
                                 zip(groups, ('downloaded', 'failed', 'dead'), strict=True)):
        return None
    return not report['failures'] and not report['dead']


if sys.flags.optimize:
    raise SystemExit('Assertions required')
def reconcile(raw, data, ledger):
    # Diagnostic copy only. Never accept the original inconsistent report.
    if len(raw['failures']) != 1:
        return None
    failure = raw['failures'][0]
    entry = ledger.get(str(failure['url']), {})
    if not (failure['error'] == entry.get('reason') == 'HTTP 404'
            and raw['metadata']['fetch_date'][:10] == entry.get('since')):
        return None
    copy = dict(data, failures=[], dead=data['dead'] + data['failures'])
    return copy if assess(copy) is not None else None


seen = set()
errors = [0, 0]
for index, rev in enumerate(('f6d55f6', '34eac2d', 'ce8c542', '41cb1b0')):
    raw = json.loads((Path(sys.argv[1])/(rev+'.json')).read_bytes())
    summary = raw['summary']
    data = dict(summary=summary)
    for k in groups:
        data[k] = [row['url'] if isinstance(row, dict) else row for row in raw[k]]
        assert all(type(x) is int or (type(x) is str and x) for x in data[k])
    gold = summary['downloaded'] == summary['total'] > 0
    a = summary['success_rate'] == 100
    b = assess(data)
    valid = len(data['items'])
    live = valid + len(data['failures'])
    assert summary['total'] not in seen
    seen.add(summary['total'])
    if not index:
        assert b is None
        ledger = json.loads((Path(sys.argv[1])/'tombstones.json').read_bytes())['urls']
        assert reconcile(raw, data, {}) is None
        key = str(data['failures'][0])
        for bad in (dict(ledger[key], since='unknown'), dict(ledger[key], reason='unknown')):
            assert reconcile(raw, data, {key: bad}) is None
        fixed = reconcile(raw, data, ledger)
        assert fixed and assess(fixed) == gold and assess(data) is None
        print('raw rejected, reconciled copy', len(fixed['dead']), assess(fixed))
    else:
        assert b is not None
    if index:
        errors[0] += a != gold
        errors[1] += b != gold
    assert assess(dict(summary=summary, **{k: data[k][::-1] for k in groups})) == b
    for k in groups:
        if data[k]:
            assert assess(dict(data, **{k: data[k][1:]})) is None
            changed = dict(data, items=[data[k][0], *data['items'][1:]])
            if k == 'items':
                changed['items'][0] = data[k][1]
            assert assess(changed) is None
    print(rev, valid, live, summary['total'], round(100*valid/live, 4),
          round(100*valid/summary['total'], 4), a, b, gold)
print('held-out errors', errors)
assert errors == [3, 0]
