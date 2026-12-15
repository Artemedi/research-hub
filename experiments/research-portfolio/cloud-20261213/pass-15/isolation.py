"""One disposable in-memory template per trial. Never connect to a server."""
from contextlib import closing
from statistics import median
import sqlite3
from time import perf_counter_ns


def read(db):
    return db.execute('SELECT id, severity FROM incidents ORDER BY id').fetchall()


def run(n, trial, commit, clone):
    start_state = [(i, (7*i+trial) % 11) for i in range(n)]
    expected = [(i, v+1 if i % 3 == 0 else v) for i, v in start_state] + [(n, 99)]
    with closing(sqlite3.connect(':memory:', isolation_level=None)) as base:
        base.execute('CREATE TABLE incidents(id INTEGER PRIMARY KEY, severity INTEGER)')
        base.executemany('INSERT INTO incidents VALUES (?,?)', start_state)
        start = perf_counter_ns()
        db = base
        if clone:
            db = sqlite3.connect(':memory:', isolation_level=None)
            base.backup(db)
        db.execute('BEGIN')
        elapsed = perf_counter_ns()-start
        size = (db.execute('PRAGMA page_size').fetchone()[0] *
                db.execute('PRAGMA page_count').fetchone()[0]) if clone else 0
        assert read(db) == start_state
        db.execute('UPDATE incidents SET severity=severity+1 WHERE id%3=0')
        db.execute('INSERT INTO incidents VALUES (?,99)', (n,))
        if commit:
            db.commit()
        assert read(db) == expected
        db.rollback()
        if clone:
            db.close()
        leaked = read(base) != start_state
        assert read(base) == (expected if commit and not clone else start_state)
        return leaked, elapsed, size


print('SQLite', sqlite3.sqlite_version)
for n in (32, 2048):
    for commit in (False, True):
        for_clone = {False: [], True: []}
        for i in range(24):
            for clone in ([False, True] if i % 2 == 0 else [True, False]):
                for_clone[clone].append(run(n, i, commit, clone))
        for clone, observations in for_clone.items():
            leaks, times, sizes = zip(*observations)
            print(n, 'commit', commit, 'clone', clone, 'leaks', sum(leaks),
                  'median_us', round(median(times)/1000, 2), 'bytes', max(sizes))
            assert sum(leaks) == (24 if commit and not clone else 0)
