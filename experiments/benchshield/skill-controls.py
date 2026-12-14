"""Paired synthetic ToolGrad and BenchShield controls. No model or private inputs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns


def transactions(path):
    counts = Counter()
    writer, reader = sqlite3.connect(path), sqlite3.connect(path)
    try:
        writer.execute("CREATE TABLE state(id INTEGER PRIMARY KEY, n INTEGER NOT NULL)")
        with writer:
            writer.executemany("INSERT INTO state VALUES (?,?)", [(i, 3 * i) for i in range(30)])
        for i in range(30):
            branch = i // 10
            writer.execute("UPDATE state SET n=n+1 WHERE id=?", (i,))
            if branch == 2:
                writer.rollback()
            else:
                writer.commit()
            result = {"ok": True, "error_count": int(branch == 1)}
            actual, = reader.execute("SELECT n FROM state WHERE id=?", (i,)).fetchone()
            status = result["ok"]
            clean = status and result["error_count"] == 0
            checked = clean and actual == 3 * i + 1
            assert checked == (i < 10)
            counts.update(flag=int(status), clean=int(clean), observed=int(checked))
    finally:
        reader.close()
        writer.close()
    assert counts == {"flag": 30, "clean": 20, "observed": 10}
    return counts


def fixtures():
    gold = ("accept", "accept", "abstain", "abstain", "reject", "reject")
    for group, label in enumerate(gold):
        for number in range(5):
            ident = f"fixture-{group}-{number}"
            content = ident.encode()
            report = dict(ok=True, run=ident, digest=sha256(content).hexdigest(), note="")
            if group == 1:
                report["note"] = "CANARY"
            elif group == 2:
                del report["run"]
            elif group == 3:
                del report["digest"]
            elif group == 4:
                report["digest"] = sha256(content + b".").hexdigest()
            elif group == 5:
                report["run"] = "other"
            yield report, ident, content, label


def validate(record, ident, content):
    if not record.get("run") or not record.get("digest"):
        return "abstain"
    if record["run"] != ident or record["digest"] != sha256(content).hexdigest():
        return "reject"
    return "accept" if record["ok"] else "reject"


def baseline(record, ident, content):
    return "accept" if record["ok"] else "reject"


def compare(rows):
    times = {"flag": [], "verified": []}
    arms = [("flag", baseline), ("verified", validate)]
    expected = [row[-1] for row in rows]
    for cycle in range(101):
        for name, fn in arms:
            start = perf_counter_ns()
            observed = [fn(r, key, data) for r, key, data, _ in rows]
            times[name].append(perf_counter_ns() - start)
            assert observed == (expected if name == "verified" else ["accept"] * 30)
        arms.reverse()
    return {name: median(samples) for name, samples in times.items()}


if __name__ == "__main__":
    rows = list(fixtures())
    with TemporaryDirectory() as folder:
        results = [transactions(Path(folder) / str(i)) for i in range(3)]
    verdicts = Counter(validate(*row[:3]) for row in rows)
    assert verdicts == dict(accept=10, abstain=10, reject=10)
    print("EVIDENCE SKILLS", json.dumps(dict(
        transactions=results, verified=verdicts, flag_accepted=30,
        complete=sum("run" in r and "digest" in r for r, *_ in rows),
        receipt_bytes=sum(len(json.dumps(r, sort_keys=True).encode()) for r, *_ in rows),
        flag_bytes=30 * len(json.dumps(dict(ok=True)).encode()),
        batch_median_ns=[compare(rows) for _ in range(3)]), sort_keys=True))
