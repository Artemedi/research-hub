"""Bound the released payload. Never publish a prefix or trust a self-reported row count."""
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

lab = runpy.run_path(str(Path(__file__).with_name("2026-12-14-reads.py")))


def release(rows, expected, max_rows, max_bytes):
    if not expected:
        return "missing_reference", b""
    output = bytearray()
    count = 0
    for row in rows:
        count += 1
        if count > max_rows:
            return "rows", b""
        line = (json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n").encode()
        if len(output) + len(line) > max_bytes:
            return "bytes", b""
        output.extend(line)
    if count != expected[0] or hashlib.sha256(output).hexdigest() != expected[1]:
        return "mismatch", b""
    return "ready", bytes(output)


def check(size):
    # Independent byte reference from the generating rule, never from the returned rows.
    reference = "".join(f"[{q},{i//12},{q*10},{i},0,1,{q+i}]\n"
                        for q in range(1, size+1) for i in range(24)).encode()
    limit = size * 24
    expected = limit, hashlib.sha256(reference).hexdigest()
    db = sqlite3.connect(":memory:")
    db.executescript("""
        ATTACH ':memory:' AS sys;
        CREATE TABLE sys.query_store_plan(query_id, plan_id PRIMARY KEY);
        CREATE TABLE sys.query_store_runtime_stats_interval(runtime_stats_interval_id PRIMARY KEY, start_time, end_time);
        CREATE TABLE sys.query_store_runtime_stats(plan_id, runtime_stats_interval_id, execution_type, count_executions, avg_cpu_time);
    """)
    db.executemany("INSERT INTO sys.query_store_plan VALUES (?,?)", ((q, q*10) for q in range(1, size+1)))
    db.executemany("INSERT INTO sys.query_store_runtime_stats_interval VALUES (?,?,?)",
                   ((i, i, i+1) for i in range(24)))
    db.executemany("INSERT INTO sys.query_store_runtime_stats VALUES (?,?,0,1,?)",
                   ((q*10, i, q+i) for q in range(1, size+1) for i in range(24)))
    db.commit()
    db.execute("PRAGMA query_only=ON")
    rows = db.execute(lab["query"], lab["params"])
    assert release(rows, expected, limit, len(reference)) == ("ready", reference)
    rows = db.execute(lab["query"], lab["params"]).fetchall()
    db.close()
    # Naive clipping returns a valid-looking complete pair for just the first five IDs.
    assert len(rows[:120]) == 120 and rows[119][0] == 5 and rows[120][0] == 6
    for data, ref, cap, length, reason in (
        (rows, expected, 120, len(reference), "rows"),
        (rows, expected, limit-1, len(reference), "rows"),
        (rows, expected, limit, len(reference)-1, "bytes"),
        (rows[:-1], expected, limit, len(reference), "mismatch"),
        ([rows[0]] + rows[:-1], expected, limit, len(reference), "mismatch"),
        ([rows[1], rows[0]] + rows[2:], expected, limit, len(reference), "mismatch"),
        (rows, None, limit, len(reference), "missing_reference"),
    ):
        assert release(data, ref, cap, length) == (reason, b"")
    print("EVIDENCE DELIVERY", size, limit, len(reference), "negative=7 leaked_bytes=0")


if __name__ == "__main__":
    for size in (50, 2000):
        check(size)
