"""Synthetic incident evidence. No project data or SQL servers required."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


def trial(reverse):
    # Labels precede both the database observations and the serialized cards.
    schedule = [(i, k, k == 'valid') for i in range(1, 5)
                for k in ('valid', 'missing', 'foreign', 'changed', 'no_effect', 'unrelated')]
    fp, fn, accepted = [0]*3, [0]*3, [0]*3
    linked = 0
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for group, kind, expected in schedule[::-1] if reverse else schedule:
            episode = f'case-{group}-{kind}'
            event = 'other' if kind == 'foreign' else episode
            with closing(sqlite3.connect(':memory:')) as db:
                db.execute('CREATE TABLE queue(id INTEGER PRIMARY KEY, state TEXT)')
                db.executemany("INSERT INTO queue VALUES (?, 'pending')", [(i,) for i in range(group)])
                count = "SELECT count(*) FROM queue WHERE state='pending'"
                before = db.execute(count).fetchone()[0]
                if kind == 'unrelated':
                    db.execute('DELETE FROM queue')
                elif kind != 'no_effect':
                    db.execute("UPDATE queue SET state='done'")
                db.commit()
                after = db.execute(count).fetchone()[0]
                done = db.execute("SELECT count(*) FROM queue WHERE state='done'").fetchone()[0]
            artifact = root/(episode+'.json')
            artifact.write_text(json.dumps(dict(event=event, before=before, after=after, done=done)))
            claim = dict(episode=episode, action='complete', expected_count=group,
                         trace=artifact.name if kind != 'missing' else None,
                         digest=sha256(artifact.read_bytes()).hexdigest())
            card = root/'card.json'
            card.write_text(json.dumps(claim))
            if kind == 'changed':
                artifact.write_bytes(artifact.read_bytes()+b' ')
            item = json.loads(card.read_bytes())
            a = bool(item['trace'])
            linked += a
            target = root/item['trace'] if a else None
            b = a and target.is_file() and sha256(target.read_bytes()).hexdigest() == item['digest']
            data = json.loads(target.read_bytes()) if b else {}
            c = (b and data['event'] == item['episode'] and item['action'] == 'complete'
                 and data['after'] == 0 and data['before'] == data['done'] == item['expected_count'])
            for j, result in enumerate((a, b, c)):
                accepted[j] += result
                fp[j] += result and not expected
                fn[j] += expected and not result
    assert (linked, accepted, fp, fn) == (20, [20, 16, 4], [16, 12, 0], [0, 0, 0])
    return len(schedule), linked, accepted, fp, fn


def substitutions(reverse):
    schedules = [(n, operation, operation == 'update') for n in range(1, 9)
                 for operation in ('update', 'different', 'recycle')]
    fp, fn = [0]*3, [0]*3
    for n, operation, expected in schedules[::-1] if reverse else schedules:
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute("CREATE TABLE queue(id INTEGER PRIMARY KEY, state TEXT)")
            db.executemany("INSERT INTO queue VALUES (?, 'pending')", [(i,) for i in range(n)])
            initial = set(db.execute("SELECT id FROM queue WHERE state='pending'"))
            db.executescript("""
                CREATE TABLE events(kind TEXT, id INTEGER, prior TEXT, current TEXT);
                CREATE TRIGGER ins AFTER INSERT ON queue BEGIN
                    INSERT INTO events VALUES ('I',new.id,NULL,new.state);
                END;
                CREATE TRIGGER del AFTER DELETE ON queue BEGIN
                    INSERT INTO events VALUES ('D',old.id,old.state,NULL);
                END;
                CREATE TRIGGER upd AFTER UPDATE ON queue BEGIN
                    INSERT INTO events VALUES ('U',old.id,old.state,new.state);
                END;
            """)
            if operation == 'update':
                db.execute("UPDATE queue SET state='done'")
            else:
                db.execute('DELETE FROM queue')
                offset = n if operation == 'different' else 0
                db.executemany("INSERT INTO queue VALUES (?, 'done')", [(i+offset,) for i in range(n)])
            db.commit()
            final = set(db.execute("SELECT id FROM queue WHERE state='done'"))
            pending = db.execute("SELECT count(*) FROM queue WHERE state='pending'").fetchone()[0]
            log = list(db.execute("SELECT * FROM events ORDER BY id"))
            # Same event identity and valid citation in all variants.
            c = pending == 0 and len(initial) == len(final) == n
            d = c and initial == final
            e = d and log == [('U', i, 'pending', 'done') for i, in sorted(initial)]
            for j, result in enumerate((c, d, e)):
                fp[j] += result and not expected
                fn[j] += expected and not result
    assert fp == [16, 8, 0] and fn == [0, 0, 0]
    return len(schedules), fp, fn


if __name__ == '__main__':
    forward = trial(False)
    assert forward == trial(True)
    print('cases, linked, accepted, false positives, false negatives', forward)
    replaced = substitutions(False)
    assert replaced == substitutions(True)
    print('substitutions, false positives, false negatives', replaced)
