"""Validate all reports against the upstream contract without keeping raw JSON."""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from jsonschema import Draft202012Validator

schema = json.loads(Path('/lab/schema.json').read_bytes())
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)


def admit(doc):
    return (doc.get('schema_version') == '1.5.0'
            and doc['server'].get('has_pg_monitor') is True and validator.is_valid(doc))


def signal(doc):
    if not admit(doc):
        return None
    n = doc['locks']['blocked_count']
    if type(n) is not int or n < 0:
        return None
    return {'source': 'pgbot', 'version': doc['schema_version'], 'waiting': n > 0}


def read(field):
    return json.loads(base64.b64decode(field, validate=True))


def restore(record, trial, saved, now):
    if not record or hashlib.sha256(record).digest() != saved:
        return None
    data = json.loads(record)
    if data['trial'] != trial or not 0 <= now-data['us'] <= 10_000_000:
        return None
    return data['graph']


def scoped(rows, first, last, start, end):
    times = [start]+[r['us'] for r in rows if start < r['us'] < end]+[end]
    gap = max(b-a for a, b in zip(times, times[1:]))
    if (len(times) < 4 or gap > 100_000 or first['us'] > start or last['us'] < end
            or any(r['graph'] != first['graph'] for r in rows+[last])):
        return None
    return len({w for w, _ in first['graph']}), gap


baseline = saved_graph = negatives = 0
record_sizes, gaps = [], []
probe_runs = extra_runs = total = other = 0
seen = Counter()
elapsed, sizes = [], []
limited = 0
messages = []
for line in sys.stdin:
    holders, waiters, role, duration, trial, origin, early, series, last, encoded, late = line.split()
    raw = base64.b64decode(encoded, validate=True)
    doc = json.loads(raw)
    validator.validate(doc)
    assert doc['schema_version'] == '1.5.0'
    if role == 'limited':
        assert doc['server']['has_pg_monitor'] is False and signal(doc) is None
        limited += 1
        continue
    assert role == 'pgbot_ro' and admit(doc)
    assert signal(dict(doc, schema_version='1.5.1')) is None
    n = doc['locks']['blocked_count']
    assert type(n) is int and n >= 0
    seen[int(holders), int(waiters), n] += 1
    h, w, start = int(holders), int(waiters), int(origin)
    end = start+int(duration)
    first, rows, after, final = map(read, (early, series, last, late))
    expected = [[f'trial_wait_{t}', f'trial_holder_{i}'] for t in 'ab'[:w] for i in range(h)]
    assert first['graph'] == expected
    msg = signal(doc)
    assert msg == {'source': 'pgbot', 'version': '1.5.0', 'waiting': bool(expected)}
    assert type(msg['waiting']) is bool
    messages.append(len(json.dumps(msg, separators=(',', ':')).encode()))
    assert scoped([], first, after, start, end) is None
    assert scoped(rows, first, dict(after, graph=None), start, end) is None
    scoped_count, gap = scoped(rows, first, after, start, end)
    assert scoped_count == w
    gaps.append(gap)
    probe = max(r['probe'] for r in rows)
    probe_runs += int(probe > 0)
    extra_runs += int(n > w and probe > 0)
    total += len(rows)
    other += int(any(r['other'] for r in rows))
    if int(trial) <= 2:
        key = f'{trial}-{holders}-{waiters}'
        payload = json.dumps(dict(first, trial=key), sort_keys=True).encode()
        record_sizes.append(len(payload))
        saved = hashlib.sha256(payload).digest()
        now = final['us']
        baseline += int(final['graph'] == expected)
        saved_graph += int(restore(payload, key, saved, now) == expected)
        for record, identity, when in [(None, key, now), (payload, key+'x', now),
                                       (payload, key, now+10_000_001), (payload+b' ', key, now)]:
            assert restore(record, identity, saved, when) is None
            negatives += 1
    elapsed.append(int(duration))
    sizes.append(len(raw))
assert limited == 1 and len(elapsed) == 36
for h, w in [(1, 1), (2, 1), (3, 1), (1, 2), (2, 2), (0, 0)]:
    counts = {n: v for (a, b, n), v in seen.items() if (a, b) == (h, w)}
    assert sum(counts.values()) == 6
    print('EVIDENCE LOCKS', h, w, counts)
presence = sum(v for (h, w, n), v in seen.items() if bool(w) == bool(n))
distinct = sum(v for (h, w, n), v in seen.items() if w == n)
edges = sum(v for (h, w, n), v in seen.items() if w*h == n)
print('EVIDENCE LOCKS presence waiters edges p95_us p95_bytes schema limited mutations',
      presence, distinct, edges, sorted(elapsed)[34], sorted(sizes)[34], 37, limited, 36)
print('EVIDENCE OBSERVER scoped samples max_gap_us with_probe over_with_probe other',
      len(gaps), total, max(gaps), probe_runs, extra_runs, other)
print('EVIDENCE GRAPH A B rejected min_bytes max_bytes',
      baseline, saved_graph, negatives, min(record_sizes), max(record_sizes))
assert (baseline, saved_graph, negatives) == (2, 12, 48)
assert presence == 36
assert len(messages) == 36
print('EVIDENCE SIGNAL n raw_bytes filtered_bytes partial_rejected changed_rejected',
      len(messages), sum(sizes), sum(messages), limited, len(messages))
