"""Supply the first 64 lines of EVENTS.jsonl at 45af58c. Never export identifiers."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import sqlite3
import sys
import tempfile

data = b'\n'.join(Path(sys.argv[1]).read_bytes().splitlines()[:64])
if sys.flags.optimize or sha256(data).hexdigest() != '835092d4422993bedad6781c445f32e7ca50db7edef23f0ae3e651a4c40a17dd':
    raise SystemExit('Pinned events and assertions required')
events = [json.loads(line) for line in data.splitlines()]
assert len(events) == len({x['event_id'] for x in events}) == 64
assert len({x['task_id'] for x in events}) == 18


def digest(rows):
    return sha256(json.dumps(rows, separators=(',', ':')).encode()).hexdigest()


def run(seed, arm, path):
    schedule = ['before']*16 + ['after']*16 + ['ok']*32
    random.Random(seed).shuffle(schedule)
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE effects(k TEXT UNIQUE, item INTEGER NOT NULL)')
    pending = set(range(64))

    def apply(i):
        key = None if arm == 'none' else events[i]['task_id' if arm == 'A' else 'event_id']
        with db:
            db.execute('INSERT INTO effects VALUES (?,?) ON CONFLICT(k) DO NOTHING', (key, i))

    for i, stage in enumerate(schedule):
        if stage != 'before':
            apply(i)
        if stage == 'ok':
            pending.remove(i)
    db.close()
    db = sqlite3.connect(path)
    assert len(pending) == 32
    for i in sorted(pending):
        apply(i)
        pending.remove(i)
    result = [row[0] for row in db.execute('SELECT item FROM effects ORDER BY rowid')]
    db.close()
    counts = Counter(result)
    metrics = (len(set(range(64))-counts.keys()), sum(n-1 for n in counts.values()), len(pending))
    assert metrics == {'none': (0, 16, 0), 'A': (46, 0, 0), 'B': (0, 0, 0)}[arm]
    if arm == 'B':
        assert counts == Counter(range(64))
    return digest(schedule), digest(result), metrics


with tempfile.TemporaryDirectory() as tmp:
    for seed in (147, 148, 149):
        seen = {}
        for repeat, order in enumerate([('A', 'B', 'none'), ('none', 'B', 'A')]):
            for arm in order:
                outcome = run(seed, arm, Path(tmp)/f'{seed}-{repeat}-{arm}')
                assert seen.setdefault(arm, outcome) == outcome
        assert len({v[0] for v in seen.values()}) == 1
        print(seed, *seen['B'])
