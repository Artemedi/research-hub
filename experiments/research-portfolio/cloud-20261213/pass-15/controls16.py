"""Supply akuz_app.py, analytics/schema.sql, analytics/cli.py and KVSET replay.py."""
import ast
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from itertools import product
import json
import math
from pathlib import Path
import re
import sqlite3
from statistics import median
import sys
import tempfile
from time import perf_counter_ns
from types import SimpleNamespace

files = [Path(p).read_bytes() for p in sys.argv[1:]]
if sys.flags.optimize or [sha256(f).hexdigest() for f in files] != [
    'a60313fdaf770454d93b6f68d9333f2ce81a400da30f1f2aa1881d9ac4edcb59',
    '1a7566860a04444f97eb56eb09811697d3d4b66ec6e7981fbc80743b780101cf',
    'e1ba0f660de8aafc0b4f97c937b02babfabcd6afb111a7742e5ef932a603de4f',
    '876744769119ded1717d141d8f97de1e6538613e45a9df71c1ce47f895a6cb28',
]:
    raise SystemExit('Pinned files and assertions required')


def extract(index, name):
    node, = [n for n in ast.parse(files[index]).body if isinstance(n, ast.FunctionDef) and n.name == name]
    scope = dict(Path=Path, re=re, json=json, sqlite3=sqlite3)
    exec(compile(ast.Module(body=[node], type_ignores=[]), name, 'exec'), scope)
    return scope[name]


candidate = extract(0, '_phase12_resume_candidate')
listing = extract(2, 'cmd_list_snapshots')
oracle = extract(3, 'oracle')


def prefix(root, arm):
    path = root/'prefix'
    cfg = SimpleNamespace(host='fixture', local_dest=root)
    errors = 0
    for i in range(12):
        data = bytes([i])*1048576
        entry = dict(host='fixture', remote='event', path=str(path), size=len(data),
                     sha256=sha256(data).hexdigest(), snapshot=dict(delta_proof_version=1,
                     device=1, inode=i+1, stored_bytes=len(data)))
        for case in ('same', 'overwrite', 'truncate', 'rotate'):
            path.write_bytes(data)
            if case == 'overwrite':
                with path.open('r+b') as out:
                    out.seek(len(data)//2)
                    out.write(b'X')
            if case == 'truncate':
                path.write_bytes(data[:-1])
            remote = dict(path='event', device=1, inode=i+1+int(case == 'rotate'), size=len(data)+1)
            picked = candidate({'downloads': {'one': entry}}, cfg, remote)
            valid = picked is not None
            if arm == 'B' and valid:
                valid = sha256(path.read_bytes()).hexdigest() == picked['sha256']
            errors += valid != (case == 'same')
    return errors


def snapshot(path):
    stream = StringIO()
    with redirect_stdout(stream):
        listing(SimpleNamespace(timeline_db=path, json=True))
    return json.loads(stream.getvalue())['snapshots']


insert = 'INSERT INTO snapshots(snapshot_id,captured_at_utc,uptime_hours) VALUES(?,?,?)'


def episodes(root, arm):
    path = root/'work'
    base = sqlite3.connect(root/'base')
    base.executescript(files[1].decode())
    base.execute(insert, ('base', '2026-01-01', 1))
    base.commit()
    times = []
    errors = 0
    for i in range(24):
        db = sqlite3.connect(path)
        base.backup(db)
        rows = [r['snapshot_id'] for r in snapshot(path)]
        assert rows == ['base']
        db.execute(insert, (str(i), '2026-01-02', 2))
        db.commit()
        assert [r['snapshot_id'] for r in snapshot(path)] == [str(i), 'base']
        start = perf_counter_ns()
        db.rollback()
        if arm == 'B':
            base.backup(db)
        times.append((perf_counter_ns()-start)/1000)
        errors += [r['snapshot_id'] for r in snapshot(path)] != ['base']
        db.close()
    base.close()
    print('reset_us', round(median(times), 2), 'main_bytes', path.stat().st_size)
    return errors


def export(root, arm):
    path = root/'series'
    db = sqlite3.connect(path)
    db.executescript(files[1].decode())
    expected = {}
    for i, v in product(range(12), (0, 1.5, None, -1, math.inf)):
        key = f'{i}/{v}'
        db.execute(insert, (key, '2026-01-01', v))
        expected[key] = v if v in (0, 1.5) else None
    db.commit()
    db.close()
    observed = {}
    for row in snapshot(path):
        value = row['uptime_hours']
        if arm == 'A':
            result = json.loads(json.dumps(value or 0))
        elif type(value) in (float, int) and math.isfinite(value) and value >= 0:
            result = json.loads(json.dumps(value, allow_nan=False))
        else:
            result = None
        observed[row['snapshot_id']] = result
    assert observed.keys() == expected.keys()
    return sum(observed[k] != v for k, v in expected.items())


def curve(root, arm):
    errors = [0, 0]
    for requests in product(((0, 0), (1, 0), (0, 1)), repeat=4):
        for width, capacity in product((1, 2), range(1, 5)):
            history, cache = [], []
            ref, local = [0]*3, [0]*3
            for request in requests:
                contiguous = [True, True]
                for end in range(width, 3, width):
                    key = request[:end]
                    page = key[-width:]
                    hit = key in history and len(set(history[len(history)-history[::-1].index(key):])) < capacity
                    for j, (found, counts) in enumerate(((hit, ref), (page in cache, local))):
                        contiguous[j] &= found
                        counts[0] += found
                        counts[1] += contiguous[j]
                        counts[2] += not found
                    history.append(key)
                    if page in cache:
                        cache.remove(page)
                    cache.append(page)
                    cache = cache[-capacity:]
            result = local if arm == 'A' else oracle(requests, capacity, width)
            errors[width-1] += result != ref
    print('width_errors', errors)
    assert errors[1] == 0
    return sum(errors)


for test in (prefix, episodes, export, curve):
    for order in ('AB', 'BA'):
        for arm in order:
            with tempfile.TemporaryDirectory() as tmp:
                errors = test(Path(tmp), arm)
                print(test.__name__, order, arm, errors)
                assert errors > 0 if arm == 'A' else errors == 0
