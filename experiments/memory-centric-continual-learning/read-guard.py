"""A/B on synthetic file replacements, with an independent manifest of expected values."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

fixture = runpy.run_path(str(Path(__file__).with_name("wiki-pg-catalogue-retention.py")))
HOST, PEER, LATE = (fixture[k] for k in ("HOST", "PEER", "LATE"))


def confirmed(root, row, counts):
    try:
        data = (root / row["source"]).read_bytes()
    except FileNotFoundError:
        return None
    counts["read_bytes"] += len(data)
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        return None
    return row["value"]


def trial(build, Query, seed):
    counts = Counter()
    with TemporaryDirectory() as work:
        root = Path(work)
        registry = root / "operations/clusters/registry.yaml"
        registry.parent.mkdir(parents=True)
        registry.write_text(f"clusters:\n  {HOST}: fixture\n  {PEER}: fixture\n")
        path = fixture["snapshot"](root, HOST, LATE, seed)
        build(root)
        old = Query(root)
        try:
            def observe(query, wanted):
                row, = fixture["read"](query, HOST)
                counts["stale"] += int(row["value"] != wanted)
                value = confirmed(root, row, counts)
                counts["held"] += int(value is None)
                counts["correct"] += int(value is not None and value == wanted)
                assert value == (wanted if wanted == row["value"] else None)

            observe(old, seed)
            stat = path.stat()
            fixture["snapshot"](root, HOST, LATE, seed + 1)
            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            assert path.stat().st_size == stat.st_size
            assert build(root)["state"] == "unchanged"
            reopened = Query(root)
            try:
                observe(reopened, seed + 1)
            finally:
                reopened.close()
            fixture["snapshot"](root, PEER, fixture["EARLY"], seed + 2)
            assert build(root)["state"] == "complete"
            observe(old, seed + 1)
            current = Query(root)
            try:
                observe(current, seed + 1)
                path.unlink()
                observe(current, None)
            finally:
                current.close()
        finally:
            old.close()
        assert (counts["stale"], counts["held"], counts["correct"]) == (3, 3, 2)
        return counts


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    git = ["git", "-C", str(target)]
    assert subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() == fixture["REVISION"]
    assert not subprocess.check_output(git + ["status", "--porcelain"])
    sys.path.insert(0, str(target / "Wiki_PG/ingestion"))
    from build_system_store import build
    from system_queries import SystemQueries

    runs = [sum((trial(build, SystemQueries, seed) for seed in range(110, 122)), Counter())
            for _ in range(3)]
    assert runs[0] == runs[1] == runs[2]
    print(json.dumps(runs))
