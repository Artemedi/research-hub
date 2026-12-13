"""Author simulation plus a separate SYNTHETIC two-worker crash model."""
import multiprocessing as mp
import os
import runpy
import sqlite3
import tempfile
from pathlib import Path


def apply(service, keyed):
    with sqlite3.connect(service) as db:
        db.execute('INSERT OR IGNORE INTO effects VALUES (?)', ('op1' if keyed else None,))


def worker(local, service, policy, event, barrier=None):
    if barrier:
        barrier.wait(timeout=10)
    db = sqlite3.connect(local, timeout=10)
    with db:
        if not db.execute("UPDATE outbox SET state='sending' WHERE state='ready'").rowcount:
            return
    if event in ('commit', 'lost'):
        apply(service, policy == 'key')
    if event != 'recover':
        os._exit(17)  # Deliberately lose the acknowledgement and process state.
    apply(service, policy == 'key')
    with db:
        db.execute("UPDATE outbox SET state='done'")


def scenario(policy, event):
    with tempfile.TemporaryDirectory() as tmp:
        local, service = (Path(tmp) / s for s in ('local', 'service'))
        with sqlite3.connect(local) as db:
            db.execute('CREATE TABLE outbox(state TEXT)')
            db.execute("INSERT INTO outbox VALUES ('ready')")
        with sqlite3.connect(service) as db:
            db.execute('CREATE TABLE effects(op TEXT UNIQUE)')
        proc = mp.Process(target=worker, args=(local, service, policy, event))
        proc.start()
        proc.join(15)
        assert proc.exitcode == 17
        with sqlite3.connect(local) as db:
            assert db.execute('SELECT state FROM outbox').fetchone() == ('sending',)
            if event == 'lost':
                # The remote commit survived but the local marker was lost.
                db.execute("UPDATE outbox SET state='ready'")
            else:
                with sqlite3.connect(service) as remote:
                    visible = remote.execute('SELECT COUNT(*) FROM effects').fetchone()[0]
                state = 'done' if visible else ('manual' if policy == 'hold' else 'ready')
                db.execute('UPDATE outbox SET state=?', (state,))
        barrier = mp.Barrier(2)
        jobs = [mp.Process(target=worker, args=(local, service, policy, 'recover', barrier))
                for _ in range(2)]
        for job in jobs:
            job.start()
        for job in jobs:
            job.join(15)
            assert job.exitcode == 0
        if event == 'late':
            apply(service, policy == 'key')
        with sqlite3.connect(service) as db:
            total = db.execute('SELECT COUNT(*) FROM effects').fetchone()[0]
        with sqlite3.connect(local) as db:
            manual = db.execute("SELECT COUNT(*) FROM outbox WHERE state='manual'").fetchone()[0]
        return total, manual


if __name__ == '__main__':
    author = runpy.run_path('/lab/replay.py')['upstream_limbo_original']('/lab', 20)
    for platform, expected in [('x', 60), ('mastodon', 0)]:
        duplicates = sum(v['duplicates'] for k, v in author.items() if k.startswith(platform + '/'))
        assert duplicates == expected
        print('EVIDENCE LIMBO simulated', platform, 'duplicates', duplicates, 'of 60')
    # Each tuple is (external effects, items held for review), before reconciliation.
    for policy, expected in {
        'retry': [(1, 0), (1, 0), (2, 0), (2, 0)],
        'hold': [(0, 1), (1, 0), (1, 1), (2, 0)],
        'key': [(1, 0), (1, 0), (1, 0), (1, 0)],
    }.items():
        for _ in range(2):
            actual = [scenario(policy, e) for e in ('dropped', 'commit', 'late', 'lost')]
            assert actual == expected, (policy, actual)
        print('EVIDENCE LIMBO synthetic', policy, actual, 'repeats=2')
