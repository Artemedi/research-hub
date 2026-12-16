"""python3 -IB counts.py path/to/observed_plans/storage/sqlite.py"""
import ast
from collections import Counter
import hashlib
from pathlib import Path
import sqlite3
from statistics import median
import sys
import tempfile
from time import perf_counter_ns

src = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or hashlib.sha256(src).hexdigest() != '3fe3226c6586d3c4019cc2336d0fa8fa266722c4dbd9d3fdf8abb02f1c506042':
    raise SystemExit('Pinned input and assertions required')
tree = ast.parse(src)
nodes = [n for n in tree.body if isinstance(n, ast.Assign) or
         isinstance(n, ast.FunctionDef) and n.name in ('initialize_sqlite_store', 'upsert_snapshots')]
scope = dict(sqlite3=sqlite3, _snapshot_to_row=lambda x: x)
exec(compile(ast.Module(body=nodes, type_ignores=[]), 'storage', 'exec',
             flags=__import__('__future__').annotations.compiler_flag), scope)
table = 'observed_plan_snapshots'
add = """INSERT INTO counts VALUES(new.query_fingerprint,new.plan_shape_hash,1)
         ON CONFLICT(q,s) DO UPDATE SET n=n+1;"""
subtract = """UPDATE counts SET n=n-1 WHERE q=old.query_fingerprint AND s=old.plan_shape_hash;
              DELETE FROM counts WHERE q=old.query_fingerprint AND s=old.plan_shape_hash AND n=0;"""


def trial(path, size, mode):
    scope['initialize_sqlite_store'](path)
    db = sqlite3.connect(path)
    sql = f'SELECT query_fingerprint,plan_shape_hash,count(*) FROM {table} GROUP BY 1,2'
    if mode != 'A':
        db.execute('CREATE TABLE counts(q TEXT,s TEXT,n INTEGER,PRIMARY KEY(q,s)) WITHOUT ROWID')
        for action, body in [('INSERT', add), ('DELETE', subtract), ('UPDATE', subtract+add)]:
            if mode != 'broken' or action != 'UPDATE':
                db.executescript(f'CREATE TRIGGER t{action} AFTER {action} ON {table} BEGIN {body} END;')
        sql = 'SELECT * FROM counts'
    rows = [dict(snapshot_id=str(i), captured_at='0', source='fixture',
                 query_fingerprint=str(i % 10), plan_shape_hash=str(i % 7)) for i in range(size)]
    truth = {}

    def valid():
        output = db.execute(sql).fetchall()
        expected = Counter(truth.values())
        return len(output) == len(expected) and {(q, s): n for q, s, n in output} == expected

    def write(batch):
        start = perf_counter_ns()
        assert scope['upsert_snapshots'](path, batch) == len(batch)
        elapsed = (perf_counter_ns()-start)/1e6
        for r in batch:
            truth[r['snapshot_id']] = (r['query_fingerprint'], r['plan_shape_hash'])
        return elapsed

    initial = write(rows)
    assert valid()
    timings = []
    for _ in range(31):
        start = perf_counter_ns()
        db.execute(sql).fetchall()
        timings.append((perf_counter_ns()-start)/1000)
    repeat = write(rows)
    assert valid()
    write([dict(rows[0], plan_shape_hash='unique')])
    if mode == 'broken':
        assert not valid()
        db.close()
        return
    assert valid()
    db.execute(f"DELETE FROM {table} WHERE snapshot_id='0'")
    db.commit()
    del truth['0']
    assert valid()
    db.execute(f'DELETE FROM {table}')
    assert not db.execute(sql).fetchall()
    db.rollback()
    assert valid()
    db.close()
    db = sqlite3.connect(path)
    assert valid()
    db.close()
    print(size, mode, round(median(timings), 2), round(initial, 2), round(repeat, 2), path.stat().st_size)
    return median(timings)


print(sqlite3.sqlite_version, 'rows arm read_us load_ms replay_ms bytes')
with tempfile.TemporaryDirectory() as tmp:
    for size in (100, 5000):
        trial(Path(tmp)/str(size), size, 'broken')
        for order in ('AB', 'BA'):
            times = {m: trial(Path(tmp)/f'{size}{order}{m}', size, m) for m in order}
            if size == 5000:
                assert times['B'] < times['A']
