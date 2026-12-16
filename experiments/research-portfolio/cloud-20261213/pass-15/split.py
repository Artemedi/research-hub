"""Supply bridge/bridge/train.py at 40cee2f. No model import or loading."""
from __future__ import annotations

import ast
from collections import namedtuple
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

source = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(source).hexdigest() != (
        '3e6706d90e9b85302221bc00b33b9d5d4c619861b3aab1ecb04d258bc6f99e18'):
    raise SystemExit('Require pinned source and assertions')
names = {'_eval_split_path', 'write_eval_split', 'load_eval_split', 'assert_eval_split_matches'}
functions = [f for f in ast.parse(source).body if isinstance(f, ast.FunctionDef) and f.name in names]
assert {f.name for f in functions} == names
scope = dict(Path=Path, json=json)
exec(compile(ast.Module(body=functions, type_ignores=[]), 'train.py', 'exec'), scope)
Pair = namedtuple('Pair', 'prompt response')


def signature(rows):
    return sha256(json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def group(i):
    rows = [Pair(f'{i} вопрос {j % 3}', str(i+j)) for j in range(4)]
    expected = signature(rows)
    changed = [rows[0]._replace(response='?'), *rows[1:]]
    variants = [rows, rows.copy(), changed, [rows[3], *rows[1:3], rows[0]],
                [rows[0]._replace(prompt='?'), *rows[1:]], rows[::-1], rows[:-1], rows, rows]
    outcomes = []
    for k, candidate in enumerate(variants):
        with TemporaryDirectory() as tmp:
            path = scope['write_eval_split'](tmp, rows)
            if k == 7:
                path.write_text(json.dumps(dict(json.loads(path.read_bytes()), n_examples=3)))
            if k == 8:
                path.unlink()
            try:
                scope['assert_eval_split_matches'](tmp, candidate)
            except (ValueError, FileNotFoundError):
                outcomes.append((False, False))
            else:
                size = json.loads(path.read_bytes())['n_examples']
                outcomes.append((True, size == len(candidate) and signature(candidate) == expected))
    assert [b for a, b in outcomes] == [True]*2 + [False]*7
    assert [a for a, b in outcomes] == [True]*4 + [False]*3 + [True, False]
    return outcomes, len(expected.encode())


data = [group(i) for i in range(12)]
assert data == [group(i) for i in reversed(range(12))][::-1]
print('accepted', [sum(pair[j] for rows, _ in data for pair in rows) for j in range(2)],
      'cases', sum(len(rows) for rows, _ in data), 'bytes', sum(n for _, n in data))
