"""Supply Wiki_PG/ingestion/controlled_retrieval_benchmark.py at d55721b."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import sqlite3
import sys
from time import perf_counter_ns

src = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(src).hexdigest() != '2c52bc2e60c26ef7f0f734c6d33a4618b06c82071596e5f4ada54cca33e455d4':
    raise SystemExit('Pinned source and assertions required')
scope = dict(json=json, re=re, sqlite3=sqlite3)
for node in ast.parse(src).body:
    if getattr(node, 'name', '') in ('where_sql', 'LexicalIndex') or (
            isinstance(node, ast.Assign) and node.targets[0].id == 'FIELDS'):
        exec(compile(ast.Module([node], []), 'benchmark.py', 'exec'), scope)

oracle = [(321, 'uuid'), (452, 'int'), (389, 'int'), (442, 'uuid'),
          (404, 'int'), (476, 'int'), (353, 'uuid'), (307, 'uuid'),
          (362, 'int'), (398, 'int'), (495, 'uuid'), (345, 'int')]
rows = []
for i, (n, key) in enumerate(oracle):
    for prefix, host, date, value, kind in [('a', 'one', 1, n-100, 'old'), ('b', 'two', 2, n+100, 'bad'),
                                            ('c', 'one', 2, n, key)]:
        rows.append(dict(id=prefix+str(i), text=f'table{i} {value} {kind}',
                         metadata=dict(host=host, snapshot_date_i=date)))
lookup = {r['id']: r for r in rows}


def answer(index, i, date, arm, first=None):
    query = f'table{i}'
    if arm == 'C':
        ids = index.rank(None, query, None, dict(host='one', snapshot_date_i=date), False, 1)
        if not ids:
            return None
        first = lookup[ids[0]]
    if first is None:
        first = lookup[index.rank(None, query, None, {}, False, 1)[0]]
    if arm == 'B':
        target = dict(host='one', snapshot_date_i=date)
        if first.get('metadata') != target:
            ids = index.rank(None, query, None, target, False, 1)
            if not ids:
                return None
            first = lookup[ids[0]]
    _, n, key = first['text'].split()
    return int(n), key


for seed in range(3):
    index = scope['LexicalIndex'](':memory:', random.Random(seed).sample(rows, len(rows)))
    assert not index.rank(None, '', None, {}, False, 1)
    for i, expected in enumerate(oracle):
        assert answer(index, i, 3, 'B') is None
        for first in (lookup['b'+str(i)], {'text':'x 0 bad'}, lookup['c'+str(i)]):
            assert answer(index, i, 2, 'B', first) == expected
        for arm in 'ABC':
            if arm == 'C':
                assert answer(index, i, 3, arm) is None
            assert answer(index, i, 1, arm) == (expected[0]-100, 'old')
            answer(index, i, 2, arm)
    for order in ('ABC', 'CBA'):
        times = {'A': [], 'B': [], 'C': []}
        errors = dict(A=0, B=0, C=0)
        exact = dict(A=0, B=0, C=0)
        for cycle in range(30):
            for i, expected in enumerate(oracle):
                for arm in order:
                    start = perf_counter_ns()
                    pair = answer(index, i, 2, arm)
                    times[arm].append(perf_counter_ns()-start)
                    errors[arm] += sum(a != b for a, b in zip(pair, expected, strict=True))
                    exact[arm] += pair == expected
        assert errors == dict(A=720, B=0, C=0) and exact == dict(A=0, B=360, C=360)
        a, b, c = [sorted(times[k])[341] for k in 'ABC']
        print(seed, order, errors, exact, 'p95 ns', a, b, c, 'within limit', 100*b <= 115*a, 100*c <= 115*a)
    index.close()
