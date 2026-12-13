"""Run unmodified SELECT on synthetic namesakes of three catalog views."""
from pathlib import Path
import sqlite3

QUERY = Path(__file__).with_suffix(".sql").read_text()
PARAMS = dict(a=0, b=20, c=40, asof=40, top_n=1, watch_id=5)


def database(reverse=False):
    db = sqlite3.connect(":memory:")
    db.executescript("""
        ATTACH ':memory:' AS sys;
        CREATE TABLE sys.query_store_plan(query_id, plan_id PRIMARY KEY);
        CREATE TABLE sys.query_store_runtime_stats_interval(runtime_stats_interval_id PRIMARY KEY, start_time, end_time);
        CREATE TABLE sys.query_store_runtime_stats(plan_id, runtime_stats_interval_id, execution_type, count_executions, avg_cpu_time);
    """)
    db.executemany("INSERT INTO sys.query_store_plan VALUES (?,?)",
                   [(q, 10*q) for q in range(1, 8)] + [(5, 51)])
    db.executemany("INSERT INTO sys.query_store_runtime_stats_interval VALUES (?,?,?)",
                   [(i, 10*i, 10*i+10) for i in range(-1, 5)])
    # Winners by volume and CPU are disjoint and rotate. Query 7 ties at the cutoff.
    rows = [(10, 0, 0, 100, 1), (20, 1, 0, 5, 100), (30, 0, 0, 2, 1),
            (40, 1, 0, 1, 5), (10, 2, 0, 1, 1), (30, 2, 0, 120, 1),
            (40, 3, 0, 4, 150), (70, 2, 0, 120, 1),
            (50, 0, 0, 1, 10), (50, 0, 0, 3, 30), (50, 0, 3, 1, 25),
            (51, 3, 0, 1, 9), (60, -1, 0, 900, 999), (60, 4, 0, 900, 999)]
    db.executemany("INSERT INTO sys.query_store_runtime_stats VALUES (?,?,?,?,?)",
                   reversed(rows) if reverse else rows)
    db.commit()
    db.execute("PRAGMA query_only=ON")
    return db


def check(reverse):
    db = database(reverse)
    result = []
    for mode, ids in enumerate(({3, 4, 7}, {1, 2, 3, 4, 7}, {1, 2, 3, 4, 5, 7})):
        rows = db.execute(QUERY, dict(PARAMS, mode=mode)).fetchall()
        assert {(r[0], r[1]) for r in rows} == {(q, w) for q in ids for w in (0, 1)}
        assert len({r[:5] for r in rows}) == len(rows)
        if mode:
            assert (1, 1, 10, 2, 0, 1, 1) in rows
            assert (2, 1, None, None, None, None, None) in rows
        if mode == 2:
            assert [r for r in rows if r[0] == 5] == [
                (5, 0, 50, 0, 0, 4, 100), (5, 0, 50, 0, 3, 1, 25),
                (5, 1, 51, 3, 0, 1, 9)]
        assert all(r[2:] == (None,)*5 for r in rows if r[:2] == (7, 0))
        result.append(rows)
    for watch, arm in [(None, 1), (1, 1), (5, 2)]:
        assert db.execute(QUERY, dict(PARAMS, mode=2, watch_id=watch)).fetchall() == result[arm]
    db.close()
    return result


if __name__ == "__main__":
    first = check(False)
    assert first == check(True)
    print("EVIDENCE COHORT rows", [len(rows) for rows in first], "orders=2 ids=3,5,6")
