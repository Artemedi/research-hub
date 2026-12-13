"""SYNTHETIC event inventory and transport completeness; no KV engine."""
import copy
import hashlib
import json
import os
import runpy
from pathlib import Path

root = Path(__file__).parent
raw = (root / 'reference.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'f286776db4e5b54770df24f139b5e35c6ffadac867d0be4c897789e823da77ff'
reference = json.loads(raw)
result = json.loads((root / 'replay.json').read_bytes())
os.environ.update(EVIDENCE='/tmp/input.json', OUTPUT='/tmp/output.json')
legacy = runpy.run_path(str(root / '2026-11-07-event-oracle.py'))['main']


def complete(doc):
    rows = doc['sequences']
    return (sorted(row['id'] for row in rows) == list(range(25))
            and all(sorted(row['transport_order']) == list(range(8))
                    and row['events'] == reference['sequences'][row['id']]['events']
                    for row in rows))


assert complete(result)
for case in ('unmodified', 'duplicate_sequence', 'duplicate_event', 'missing_sequence', 'missing_delivery'):
    test = copy.deepcopy(result)
    rows = test['sequences']
    if case == 'duplicate_sequence':
        rows[1] = rows[0]
    elif case == 'duplicate_event':
        rows[0]['events'].append(rows[0]['events'][0])
    elif case == 'missing_sequence':
        rows.pop()
    elif case == 'missing_delivery':
        rows[0]['transport_order'].pop()
    Path('/tmp/input.json').write_text(json.dumps(test))
    try:
        legacy()
    except AssertionError:
        assert case == "missing_delivery"
    else:
        assert case != "missing_delivery"
    assert complete(test) == (case == 'unmodified')
print('EVIDENCE KVTether synthetic sequences=25 events=200 legacy_missed=3 new_rejected=4')
