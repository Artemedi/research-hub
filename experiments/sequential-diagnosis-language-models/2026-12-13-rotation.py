"""Rotation of the two Top-N lists on an equal-interval synthetic workload."""
from pathlib import Path
import json
import runpy
import sqlite3
import time
import zlib

collect = runpy.run_path(str(Path(__file__).with_name("2026-12-13-coverage.py")))["collect"]
manifest = dict(database="example", epoch="first", complete=True)


def exercise(shift):
    db = sqlite3.connect(":memory:")
    db.executescript("""
        ATTACH ':memory:' AS sys;
        CREATE TABLE sys.query_store_plan(query_id, plan_id PRIMARY KEY);
        CREATE TABLE sys.query_store_runtime_stats_interval(runtime_stats_interval_id PRIMARY KEY, start_time, end_time);
        CREATE TABLE sys.query_store_runtime_stats(plan_id, runtime_stats_interval_id, execution_type, count_executions, avg_cpu_time);
    """)
    db.executemany("INSERT INTO sys.query_store_runtime_stats_interval VALUES (?,?,?)",
                   [(i, i, i+1) for i in range(24)])
    db.executemany("INSERT INTO sys.query_store_plan VALUES (?,?)", ((q, q*10) for q in range(1, 2001)))

    def data():
        for q in range(1, 2001):
            for i in range(24):
                offset = shift if i >= 12 else 0
                n = 100 if 1 + offset <= q <= 50 + offset else 1
                cost = 200 if 101 + offset <= q <= 150 + offset else 1
                yield q*10, i, 0, n, cost

    db.executemany("INSERT INTO sys.query_store_runtime_stats VALUES (?,?,?,?,?)", data())
    db.commit()
    db.execute("PRAGMA query_only=ON")
    old = set(range(1, 51)) | set(range(101, 151))
    current = {q + shift for q in old}
    for mode, expected in enumerate((current, old | current, old | current | {2000})):
        params = dict(a=0, b=12, c=24, asof=24, top_n=50, watch_id=2000, mode=mode)
        start = time.perf_counter_ns()
        status, rows = collect(db, params, [manifest, manifest])
        elapsed = (time.perf_counter_ns() - start) // 1000
        assert status == "ready" and {r[0] for r in rows} == expected
        assert len(rows) == 24 * len(expected)
        assert {(r[0], r[3]) for r in rows} == {(q, i) for q in expected for i in range(24)}
        for q, win, plan, i, kind, n, cpu in rows:
            assert (win, plan, kind) == (i // 12, q*10, 0)
            winners = current if win else old
            assert (n, cpu) == ((1, 1) if q not in winners else (100, 100) if q <= 100 else (1, 200))
        fields = ("query_id", "window", "plan_id", "runtime_stats_interval_id", "execution_type",
                  "count_executions", "total_cpu_us")
        raw = b"".join((json.dumps(dict(zip(fields, row, strict=True)), separators=(",", ":")) + "\n").encode()
                       for row in rows)
        print("EVIDENCE ROTATION", json.dumps(dict(shift=shift, mode=mode, queries=len(expected),
              lost=len(old-expected), rows=len(rows), bytes=len(raw), gzip=len(zlib.compress(raw, 6, wbits=31)),
              sqlite_us=elapsed)))
    db.close()


for moved in (0, 25, 50):
    exercise(moved)
