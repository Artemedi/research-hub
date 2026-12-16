"""Supply src/paper2project/execution.py at c3bbe09. No runner imports."""
import ast
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(source).hexdigest() != (
        '7009cea3cc8fba659368878d56c07f9d50cb5cbe5751cf48ad230a7615370dfb'):
    raise SystemExit('Pinned source and assertions required')
names = {'strict_equal', 'extract', 'matches', 'number', 'score'}
defs = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name in names]
assert len(defs) == len(names)
scope = dict(ARMS=('baseline', 'candidate'), math=math)
exec(compile(ast.Module(body=defs, type_ignores=[]), 'execution.py', 'exec'), scope)


def compare(expected, observed, fault='normal', reverse=False):
    metrics = [dict(name=k, path=k, expected=dict(baseline=v, candidate=v)) for k, v in expected.items()]
    plan = dict(kind='reproduction', metrics=metrics[::-1] if reverse else metrics)
    base = dict(result=expected, exit_code=0, error=None, timed_out=False)
    cand = dict(result=observed, exit_code=int(fault == 'exit'),
                error='failure' if fault == 'error' else None, timed_out=fault == 'timeout')
    checks, reproduced, benefit = scope['score'](plan, dict(baseline=base, candidate=cand))
    assert benefit is None and len(checks) == 2*len(expected)
    return reproduced, len(json.dumps(checks, separators=(',', ':')).encode())


def behavior(i):
    n = len(range(i))
    table = []
    for claim, result, fault in product((False, True), (i, i+1, None),
                                        ('normal', 'exit', 'error', 'timeout')):
        observed = {'claim': claim}
        if result is not None:
            observed['count'] = result
        passed, _ = compare({'count': n}, observed, fault)
        gold = result == i and fault == 'normal'
        assert passed == gold
        table.append((claim != gold, passed))
    return sum(a for a, _ in table), sum(b for _, b in table)


def composition(i):
    a, b, c = i, i+3, i+7
    expected = dict(total=3*i+10, parts=[a, b, c])
    rows = (expected, dict(expected, parts=[b, a, c]), dict(expected, parts=[a+1, b-1, c]),
            dict(expected, parts=[a, b]), dict(expected, parts=[str(a), b, c]),
            dict(expected, total=3*i+9), None)
    sizes = [0, 0]
    errors = 0
    for j, observed in enumerate(rows):
        baseline, size = compare(dict(total=3*i+10), observed)
        candidate, length = compare(expected, observed)
        assert candidate == (j == 0)
        assert compare(expected, observed, reverse=True) == (candidate, length)
        errors += baseline != (j == 0)
        sizes[0] += size
        sizes[1] += length
    return errors, *sizes


for experiment in (behavior, composition):
    results = [experiment(i) for i in range(1, 13)]
    assert results == [experiment(i) for i in range(12, 0, -1)][::-1]
    totals = list(map(sum, zip(*results, strict=True)))
    assert totals[0] > 0
    print(experiment.__name__, totals)
