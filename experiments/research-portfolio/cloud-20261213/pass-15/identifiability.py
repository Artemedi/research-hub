"""Supply experiments/kvset/cloud-20261213/replay.py. No session data."""
import ast
from collections import defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(source).hexdigest() != (
        '876744769119ded1717d141d8f97de1e6538613e45a9df71c1ce47f895a6cb28'):
    raise SystemExit('Pinned oracle and assertions required')
fn, = [f for f in ast.parse(source).body if getattr(f, 'name', '') == 'oracle']
scope = {}
exec(compile(ast.Module(body=[fn], type_ignores=[]), 'replay.py', 'exec'), scope)


def distance(seq, capacity):
    last = {}
    hits = 0
    for i, value in enumerate(seq):
        if value in last and len(set(seq[last[value]+1:i])) < capacity:
            hits += 1
        last[value] = i
    return hits


for width in (1, 4):
    groups = defaultdict(set)
    for seq in product(range(3), repeat=5):
        requests = [[v]*width for v in seq]
        curve = tuple(distance(seq, c) for c in (1, 2, 3))
        for cap, hits in enumerate(curve, 1):
            for trace in (requests, [[2-v]*width for v in seq]):
                assert scope['oracle'](trace, cap, width) == [hits, hits, len(seq)-hits]
        counters = tuple((i*width, width*scope['oracle'](requests[:i], 1, width)[0])
                         for i in range(1, 6))
        groups[counters].add(curve)
    ambiguous = sum(len(curves) > 1 for curves in groups.values())
    assert ambiguous
    print(width, len(groups), ambiguous, max(map(len, groups.values())))
