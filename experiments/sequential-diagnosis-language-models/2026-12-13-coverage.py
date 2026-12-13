"""Offline preflight for the cohort SELECT. A complete grid alone cannot prove capture."""
from pathlib import Path
import runpy
import sqlite3

lab = runpy.run_path(str(Path(__file__).with_name("2026-12-13-cohort.py")))


def collect(db, params, sources):
    a, b, c = (params[k] for k in ("a", "b", "c"))
    if not a < b < c or b-a != c-b or c > params["asof"]:
        return "bounds", []
    if params["top_n"] < 1 or params["mode"] not in (0, 1, 2):
        return "parameters", []
    if len(sources) != 2 or not all(s.get("complete") is True for s in sources):
        return "capture", []
    for key in ("database", "epoch"):
        if not sources[0].get(key) or sources[0][key] != sources[1].get(key):
            return "source", []
    spans = db.execute("""
        SELECT runtime_stats_interval_id,start_time,end_time
        FROM sys.query_store_runtime_stats_interval
        WHERE start_time < ? AND end_time > ? ORDER BY start_time""", (c, a)).fetchall()
    cursor, seen = a, set()
    for ident, start, end in spans:
        if ident in seen or start != cursor or end <= start or start < b < end:
            return "coverage", []
        cursor = end
        seen.add(ident)
    if cursor != c:
        return "coverage", []
    return "ready", db.execute(lab["QUERY"], params).fetchall()


def check():
    params = dict(lab["PARAMS"], mode=2)
    manifest = dict(database="example", epoch="first", complete=True)
    pair = [manifest, manifest.copy()]
    db = lab["database"]()
    status, rows = collect(db, params, pair)
    assert status == "ready" and rows == lab["check"](False)[2]
    for patch, reason in [
        ({"asof": 39}, "bounds"), ({"b": 21}, "bounds"), ({"top_n": 0}, "parameters"),
        ({"mode": 9}, "parameters"), ({"a": 1, "b": 21, "c": 41, "asof": 50}, "coverage"),
        ({"a": 0, "b": 15, "c": 30}, "coverage"),
    ]:
        assert collect(db, params | patch, pair) == (reason, [])
    for patch, reason in [
        ({"complete": False}, "capture"), ({"complete": None}, "capture"),
        ({"database": "other"}, "source"), ({"epoch": "reset"}, "source"),
    ]:
        assert collect(db, params, [manifest, manifest | patch]) == (reason, [])
    db.close()
    # Modify only in-memory fixture metadata before entering the read-only evaluation.
    for bounds in ((11, 20), (9, 20), (10, 21), (10, 10)):
        source = lab["database"]()
        db = sqlite3.connect(":memory:")
        db.execute("ATTACH ':memory:' AS sys")
        for table in ("query_store_plan", "query_store_runtime_stats_interval", "query_store_runtime_stats"):
            ddl, = source.execute("SELECT sql FROM sys.sqlite_master WHERE name=?", (table,)).fetchone()
            db.execute(ddl.replace("CREATE TABLE ", "CREATE TABLE sys.", 1))
            rows = source.execute(f"SELECT * FROM sys.{table}").fetchall()
            marks = ",".join("?" for _ in rows[0])
            db.executemany(f"INSERT INTO sys.{table} VALUES ({marks})", rows)
        source.close()
        db.execute("UPDATE sys.query_store_runtime_stats_interval SET start_time=?, end_time=? "
                   "WHERE runtime_stats_interval_id=1", bounds)
        db.commit()
        db.execute("PRAGMA query_only=ON")
        unguarded = db.execute(lab["QUERY"], params).fetchall()
        assert {r[1] for r in unguarded if r[2] is not None} == {0, 1}
        assert collect(db, params, pair) == ("coverage", [])
        db.close()
    print("EVIDENCE COVERAGE valid=1 rejected=14 both_windows_still_nonempty=4")


if __name__ == "__main__":
    check()
