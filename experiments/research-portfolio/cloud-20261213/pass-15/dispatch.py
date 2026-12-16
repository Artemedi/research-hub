"""Supply fingerprints-14.json and compact JSON [[sha,created_at],...] in search order."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile

pins, history = [Path(p).read_bytes() for p in sys.argv[1:]]
if sys.flags.optimize or [hashlib.sha256(x).hexdigest() for x in (pins, history)] != [
    '2075ce48fb7e49fd9756d42d1645c18f395ae4cf3aa09e7332db97a0ca0f90bb',
    'aa5005546ebf90bbe17caaf5be3428d290db7b7c876240e990873dd1cada0123',
]:
    raise SystemExit('Pinned data and assertions required')
messages = dict(enumerate(sorted(json.loads(pins)['card_sha256'].values()), 1))
events = sorted(json.loads(history), key=lambda x: x[1])
assert len(messages) == 45 and len(set(t for _, t in events)) == len(events) == 50


def transfer(arm, path):
    output = []
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE inbox(id INTEGER PRIMARY KEY, body TEXT, sent INTEGER DEFAULT 0)')

    def receive(key, body, online):
        if arm == 'A':
            if online:
                output.append((key, body))
            return True
        db.execute('INSERT OR IGNORE INTO inbox(id,body) VALUES(?,?)', (key, body))
        payload, sent = db.execute('SELECT body,sent FROM inbox WHERE id=?', (key,)).fetchone()
        if payload != body:
            return False
        if online and not sent:
            output.append((key, body))
            db.execute('UPDATE inbox SET sent=1 WHERE id=?', (key,))
        return True

    for key, body in messages.items():
        receive(key, body, key % 3 != 0)
        if key % 3 and not key % 2:
            receive(key, body, True)
    db.commit()
    db.close()
    db = sqlite3.connect(path)
    for key, body in db.execute('SELECT id,body FROM inbox WHERE sent=0').fetchall():
        receive(key, body, True)
    db.commit()
    missing = len(messages.keys() - {k for k, _ in output})
    duplicate = len(output) - len(set(output))
    if arm == 'B':
        assert Counter(output) == Counter(messages.items())
    altered = sum(receive(k, v+'!', True) for k, v in messages.items())
    db.close()
    assert (missing, duplicate, altered) == ((15, 15, 45) if arm == 'A' else (0, 0, 0))
    print(arm, missing, duplicate, altered)


def poll(arm):
    cursors, seen, errors, uncertain, deliveries = {}, set(), [], set(), []

    def step(rows, failed=None, ack=True):
        prior = cursors.copy()
        for i, (key, date) in rows:
            src = i % 2
            if src == failed:
                errors.append(src)
                continue
            if arm == 'A':
                if date <= prior.get('global', ''):
                    continue
                cursors['global'] = date
            else:
                if key in seen or key in uncertain:
                    continue
                if not ack:
                    uncertain.add(key)
                    continue
                seen.add(key)
                cursors[src] = max(date, cursors.get(src, ''))
            deliveries.append(key)

    rows = list(enumerate(events, 1))
    step([(i, e) for i, e in rows[:30] if i % 7], failed=1)
    if arm == 'B':
        assert set(errors) == {1} and 1 not in cursors
        snapshot = cursors.copy()
        step(rows[30:31], ack=False)
        step(rows[30:31])
        assert snapshot == cursors and len(uncertain) == 1 and rows[30][1][0] not in deliveries
        # Separate clean replay after discarding the isolated ACK probe.
        uncertain.clear()
    step(rows)
    loss = len(set(k for k, _ in events)-set(deliveries))
    assert len(deliveries) == len(set(deliveries))
    assert loss == (17 if arm == 'A' else 0)
    print(arm, loss, len(deliveries))


for experiment in ('transfer', 'poll'):
    for order in ('AB', 'BA'):
        for arm in order:
            with tempfile.TemporaryDirectory() as tmp:
                if experiment == 'transfer':
                    transfer(arm, Path(tmp)/'queue')
                else:
                    poll(arm)
