"""Offline recovery after incomplete reads and lost local state."""
from contextlib import closing
from hashlib import sha256
import multiprocessing as mp
import os
from pathlib import Path
import random
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter_ns


def deliver(db, key, keyed):
    with db:
        db.execute('INSERT OR IGNORE INTO effects VALUES (?, ?)', (key, key if keyed else None))


def first(root, schedule, keyed):
    with closing(sqlite3.connect(root/'outbox')) as box, closing(sqlite3.connect(root/'inbox')) as dest:
        for i, stage in schedule:
            with box:
                box.execute("UPDATE jobs SET state='sending' WHERE id=?", (i,))
            if stage in ('visible', 'hidden', 'lost'):
                deliver(dest, i, keyed)
            if stage == 'visible':
                with dest:
                    dest.execute('INSERT INTO replica VALUES (?)', (i,))
            if stage == 'late':
                with dest:
                    dest.execute('INSERT INTO inflight VALUES (?)', (i,))
    os._exit(17)  # No local acknowledgement survives.


def recover(root, sequence, policy, gate):
    with closing(sqlite3.connect(root/'outbox')) as box, closing(sqlite3.connect(root/'inbox')) as dest:
        gate.wait(10)
        for i in sequence:
            with box:
                if not box.execute("UPDATE jobs SET state='checking' WHERE id=? AND state IN ('sending','ready')",
                                   (i,)).rowcount:
                    continue
                prior, = box.execute('SELECT prior FROM jobs WHERE id=?', (i,)).fetchone()
            visible = dest.execute('SELECT 1 FROM replica WHERE id=?', (i,)).fetchone()
            outcome = 'done'
            if not visible:
                if policy == 'hold' and prior == 'sending':
                    outcome = 'manual'
                else:
                    deliver(dest, i, policy == 'unique')
            with box:
                box.execute('UPDATE jobs SET state=? WHERE id=?', (outcome, i))


def scenario(policy):
    schedule = list(enumerate(['before', 'visible', 'hidden', 'late', 'lost']*8))
    random.Random(147).shuffle(schedule)
    sequence = [i for i, _ in schedule]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with closing(sqlite3.connect(root/'outbox')) as box, closing(sqlite3.connect(root/'inbox')) as dest:
            dest.executescript('CREATE TABLE effects(id,token UNIQUE); CREATE TABLE replica(id); CREATE TABLE inflight(id);')
            box.execute('CREATE TABLE jobs(id PRIMARY KEY,state,prior)')
            with box:
                box.executemany("INSERT INTO jobs VALUES (?,'ready','ready')", [(i,) for i in sequence])
            child = mp.Process(target=first, args=(root, schedule, policy == 'unique'))
            child.start()
            child.join(20)
            assert child.exitcode == 17
            with box:
                box.executemany("UPDATE jobs SET state='ready' WHERE id=?", [(i,) for i,k in schedule if k == 'lost'])
                box.execute('UPDATE jobs SET prior=state')
            gate = mp.Barrier(2)
            workers = [mp.Process(target=recover, args=(root, order, policy, gate))
                       for order in (sequence, sequence[::-1])]
            start = perf_counter_ns()
            for proc in workers:
                proc.start()
            for proc in workers:
                proc.join(20)
                assert proc.exitcode == 0
            elapsed = (perf_counter_ns()-start)//1000
            for i, in dest.execute('SELECT id FROM inflight').fetchall():
                deliver(dest, i, policy == 'unique')
            totals = dict(dest.execute('SELECT id, count(*) FROM effects GROUP BY id'))
            status = dict(box.execute('SELECT id,state FROM jobs'))
            assert set(status.values()) <= {'manual','done'} and len(status)==40
            outcomes = [(i, k, totals.get(i, 0), status[i]) for i,k in schedule]
            result = (sum(n>1 for _,_,n,_ in outcomes), sum(n==0 for _,_,n,_ in outcomes),
                      sum(s=='manual' for _,_,_,s in outcomes))
            print('EVIDENCE LAG', policy, result, elapsed, sha256(repr(outcomes).encode()).hexdigest())
            assert result == {'retry': (24,0,0), 'hold': (8,8,24), 'unique': (0,0,0)}[policy]
            return outcomes


if __name__ == '__main__':
    mp.set_start_method('spawn')
    for policy in ('retry', 'hold', 'unique'):
        assert scenario(policy) == scenario(policy)
