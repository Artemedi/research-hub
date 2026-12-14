"""Count evaluations of a synthetic CPU value, not physical reads or SQL Server I/O."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3

source = Path(__file__).with_name("2026-12-13-cohort.sql").read_bytes()
assert hashlib.sha256(source).hexdigest() == "81d2881237814a23f34c32eb822d6cf9a0308b5ca7d3d4bdf913e77a0918e397"
query = source.decode()
periods, rest = query.split(", cells AS (")
body, ranked = rest.split("), ranked AS (")
create = "CREATE TEMP TABLE cells AS " + periods.replace(";WITH", "WITH", 1) + body
frozen = periods + ", ranked AS (" + ranked
twice = query.replace("), ranked AS (", "), second_copy AS (" + body + "), ranked AS (").replace(
    "LEFT JOIN cells AS d", "LEFT JOIN second_copy AS d")
params = dict(a=0, b=12, c=24, asof=24, top_n=5, watch_id=1, mode=2)


def trial(arm, size):
    counts = Counter()

    def observe(plan, interval, cpu):
        counts[plan, interval] += 1
        return cpu

    db = sqlite3.connect(":memory:")
    db.create_function("observe", 3, observe)
    db.executescript("""
        PRAGMA temp_store=MEMORY;
        ATTACH ':memory:' AS sys;
        CREATE TABLE sys.query_store_plan(query_id, plan_id PRIMARY KEY);
        CREATE TABLE sys.query_store_runtime_stats_interval(runtime_stats_interval_id PRIMARY KEY, start_time, end_time);
        CREATE TABLE sys.samples(p, i, cpu);
        CREATE VIEW sys.query_store_runtime_stats AS
        SELECT p AS plan_id, i AS runtime_stats_interval_id, 0 AS execution_type,
               1 AS count_executions, observe(p,i,cpu) AS avg_cpu_time FROM samples;
    """)
    db.executemany("INSERT INTO sys.query_store_plan VALUES (?,?)", ((q, q*10) for q in range(1, size+1)))
    db.executemany("INSERT INTO sys.query_store_runtime_stats_interval VALUES (?,?,?)",
                   ((i, i, i+1) for i in range(24)))
    db.executemany("INSERT INTO sys.samples VALUES (?,?,?)",
                   ((q*10, i, q+i) for q in range(1, size+1) for i in range(24)))
    db.commit()
    sql = {"native": query, "twice": twice, "frozen": frozen}[arm]
    before = db.execute("PRAGMA temp.page_count").fetchone()[0]
    if arm == "frozen":
        db.execute(create, params)
        assert db.execute("SELECT COUNT(*) FROM temp.cells").fetchone()[0] == 24*size
    pages = db.execute("PRAGMA temp.page_count").fetchone()[0] - before
    db.execute("PRAGMA query_only=ON")
    rows = db.execute(sql, params).fetchall()
    # All counts tie at the cutoff. The baseline intentionally retains every query.
    assert rows == [(q, i//12, q*10, i, 0, 1, q+i) for q in range(1, size+1) for i in range(24)]
    assert len(counts) == 24*size
    if arm != "native":
        assert set(counts.values()) == ({1} if arm == "frozen" else {2})
    result = dict(arm=arm, ids=size, cells=len(counts), evaluations=sum(counts.values()),
                  explicit_temp_bytes=pages * db.execute("PRAGMA temp.page_size").fetchone()[0])
    db.close()
    return result


if __name__ == "__main__":
    for size in (50, 2000):
        for arm in ("native", "twice", "frozen"):
            result = trial(arm, size)
            assert result == trial(arm, size)
            print("EVIDENCE READS", json.dumps(result, sort_keys=True))
