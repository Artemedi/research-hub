"""Paired delivery controls for the same synthetic snapshot. No SQL Server connection."""
import hashlib
import json
from pathlib import Path
import resource
import runpy
import sqlite3
import subprocess
import sys
import time
import zlib

BASE = Path(__file__).with_name("2026-12-13-cost.py")
fixture = runpy.run_path(str(BASE))


def send(arm):
    db = sqlite3.connect(fixture["ROOT"].as_uri() + "?mode=ro&immutable=1", uri=True)
    size = 2000 if arm in ("buffer", "stream") else 50
    hint = "NOT INDEXED" if arm == "scan50" else "INDEXED BY grouped"
    sql = f"""SELECT q,p,i,k,sum(n),sum(n*cpu) FROM stats {hint}
              WHERE q <= ? GROUP BY q,p,i,k ORDER BY q,p,i,k"""
    plan = list(db.execute("EXPLAIN QUERY PLAN " + sql, (size,)))
    assert ("SCAN stats" if arm == "scan50" else "SEARCH stats") in plan[0][-1]
    fields = fixture["FIELDS"] + ("count_executions", "total_cpu_us")
    digest = hashlib.sha256()
    compressor = zlib.compressobj(6, wbits=31)
    count = raw = compressed = 0
    start, cpu = time.perf_counter_ns(), time.process_time_ns()
    rows = db.execute(sql, (size,))
    if arm == "buffer":
        rows = rows.fetchall()
    for row in rows:
        data = (json.dumps(dict(zip(fields, row, strict=True)), separators=(",", ":")) + "\n").encode()
        raw += len(data)
        compressed += len(compressor.compress(data))
        digest.update(data)
        count += 1
    compressed += len(compressor.flush())
    wall_ms = (time.perf_counter_ns() - start) / 1e6
    cpu_ms = (time.process_time_ns() - cpu) / 1e6
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    db.close()
    assert count == size * 96
    print(json.dumps(dict(arm=arm, rows=count, raw=raw, gzip=compressed, digest=digest.hexdigest(),
                          wall_ms=round(wall_ms, 3), cpu_ms=round(cpu_ms, 3), rss_kib=peak)))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        send(sys.argv[1])
    else:
        fixture["seed"]()
        refs = {}
        for arm in ("detail50", "detail2000"):
            result = json.loads(subprocess.check_output([sys.executable, "-B", str(BASE), arm]))
            refs[result["rows"]] = result
        arms = ["buffer", "stream", "index50", "scan50"]
        for repeat in range(6):
            for arm in (arms if repeat % 2 == 0 else reversed(arms)):
                output = subprocess.check_output([sys.executable, "-B", __file__, arm], text=True)
                result = json.loads(output)
                ref = refs[result["rows"]]
                assert all(result[k] == ref[k] for k in ("digest", "raw", "gzip"))
                print("EVIDENCE QSFIT", repeat, output.strip(), flush=True)
