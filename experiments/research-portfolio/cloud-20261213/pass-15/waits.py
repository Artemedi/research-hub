"""Validate all reports against the upstream contract without keeping raw JSON."""
import base64
from collections import Counter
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


seen = Counter()
elapsed, sizes = [], []
limited = 0
for line in sys.stdin:
    holders, waiters, role, duration, encoded = line.split()
    raw = base64.b64decode(encoded, validate=True)
    doc = json.loads(raw)
    validator.validate(doc)
    assert doc['schema_version'] == '1.5.0'
    if role == 'limited':
        assert doc['server']['has_pg_monitor'] is False and not admit(doc)
        limited += 1
        continue
    assert role == 'pgbot_ro' and admit(doc)
    assert not admit(dict(doc, schema_version='1.5.1'))
    n = doc['locks']['blocked_count']
    assert type(n) is int and n >= 0
    seen[int(holders), int(waiters), n] += 1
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
assert presence == 36
