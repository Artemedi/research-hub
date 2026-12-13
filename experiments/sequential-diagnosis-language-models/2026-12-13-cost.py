"""Isolated synthetic projection/serialization costs, not SQL Server timings."""
import hashlib
import json
from pathlib import Path
import resource
import sqlite3
import subprocess
import sys
import time
import zlib

ROOT = Path("/tmp/qs.db")
FIELDS = ("query_id", "plan_id", "runtime_stats_interval_id", "execution_type")
ARMS = {"summary": 2000, "detail50": 50, "detail2000": 2000}


def seed():
    db = sqlite3.connect(ROOT)
    db.execute("CREATE TABLE stats(q INTEGER, p INTEGER, i INTEGER, k INTEGER, n INTEGER, cpu INTEGER)")
    # Each key has a pair of rows with different counts and average CPU.
    db.executemany("INSERT INTO stats VALUES(?,?,?,?,?,?)", (
        (q, 2*q+p, i, k, n, (q % 101) + 10*p + i + k + n)
        for q in range(1, 2001) for p in (0, 1) for i in range(24)
        for k in (0, 3) for n in (1, 3)))
    db.execute("CREATE INDEX grouped ON stats(q,p,i,k)")
    db.commit()
    assert db.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 384000
    db.close()


def measure(arm):
    db = sqlite3.connect(ROOT.as_uri() + "?mode=ro&immutable=1", uri=True)
    full = arm != "summary"
    cols = "q,p,i,k" if full else "q"
    statement = (f"SELECT {cols},sum(n),sum(n*cpu) FROM stats WHERE q <= ? "
                 f"GROUP BY {cols} ORDER BY {cols}")
    keys = FIELDS[:4 if full else 1] + ("count_executions", "total_cpu_us")
    raw = compressed = count = 0
    digest = hashlib.sha256()
    compressor = zlib.compressobj(6, wbits=31)
    expected_rows = ARMS[arm] * (96 if full else 1)
    wall, cpu = time.perf_counter_ns(), time.process_time_ns()
    rows = db.execute(statement, (ARMS[arm],)).fetchall()
    query_ms = (time.perf_counter_ns() - wall) / 1e6
    for row in rows:
        data = (json.dumps(dict(zip(keys, row, strict=True)), separators=(",", ":")) + "\n").encode()
        raw += len(data)
        compressed += len(compressor.compress(data))
        digest.update(data)
        count += 1
    compressed += len(compressor.flush())
    cpu_ms = (time.process_time_ns() - cpu) / 1e6
    wall_ms = (time.perf_counter_ns() - wall) / 1e6
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    assert count == expected_rows
    for index, row in enumerate(rows):
        if full:
            q, within = divmod(index, 96)
            q += 1
            p, remainder = divmod(within, 48)
            i, kind = divmod(remainder, 2)
            k = 3 * kind
            assert row == (q, 2*q+p, i, k, 4, 4*(q % 101 + 10*p + i + k) + 10)
        else:
            q = index + 1
            # Mean offsets: plan 5, interval 11.5, type 1.5, weighted fragment 2.5.
            assert row == (q, 384, 384*(q % 101) + 7872)
    db.close()
    print(json.dumps(dict(arm=arm, rows=count, raw=raw, gzip=compressed,
                          digest=digest.hexdigest(), query_ms=round(query_ms, 3),
                          cpu_ms=round(cpu_ms, 3), wall_ms=round(wall_ms, 3), rss_kib=peak)))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        measure(sys.argv[1])
    else:
        seed()
        print("EVIDENCE QSCOST engine", sqlite3.sqlite_version, sys.version.split()[0])
        reference = {}
        for repeat in range(6):
            order = list(ARMS)
            shift = repeat % 3
            for arm in order[shift:] + order[:shift]:
                output = subprocess.check_output([sys.executable, "-B", __file__, arm], text=True)
                result = json.loads(output)
                stable = {k: result[k] for k in ("rows", "raw", "gzip", "digest")}
                assert reference.setdefault(arm, stable) == stable
                print("EVIDENCE QSCOST", repeat, output.strip(), flush=True)
