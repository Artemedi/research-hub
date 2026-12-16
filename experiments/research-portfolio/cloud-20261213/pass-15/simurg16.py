"""Supply src/simurg/data/evaluate.py at 2831a92. Extract only the score function."""
import ast
from hashlib import sha256
from itertools import combinations, product
from math import isnan
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(source).hexdigest() != 'd5b56d39f3c3fe69b8946cb06723e88ee5b9dc23f016721654f2b202251999b1':
    raise SystemExit('Pinned source and assertions required')
node, = [x for x in ast.parse(source).body if getattr(x, 'name', '') == '_auroc']
scope = {}
exec(compile(ast.Module(body=[node], type_ignores=[]), 'evaluate', 'exec'), scope)


def midrank(scores, labels):
    pos = sum(labels)
    neg = len(labels)-pos
    if not pos or not neg:
        return float('nan')
    ordered = sorted(scores)
    ranks = {v: sum(i for i, x in enumerate(ordered, 1) if x == v)/ordered.count(v)
             for v in set(ordered)}
    return (sum(ranks[x] for x, y in zip(scores, labels) if y)-pos*(pos+1)/2)/(pos*neg)


for n in (1, 3):
    labels = [1]*n + [0]*(6-n)
    cases = list(product((0., 0.5, 1.), repeat=6))
    pairs = [list(product(row[:n], row[n:])) for row in cases]
    truth = [sum((a > b)+0.5*(a == b) for a, b in group)/len(group) for group in pairs]
    for order in ('AB', 'BA'):
        for arm in order:
            score = scope['_auroc'] if arm == 'A' else midrank
            assert isnan(score([0]*6, [1]*6)) and isnan(score([0]*6, [0]*6))
            values = [score(row, labels) for row in cases]
            assert values == [score(row[::-1], labels[::-1]) for row in cases]
            assert all(value == reference for value, reference, group in zip(values, truth, pairs)
                       if all(a != b for a, b in group))
            errors = sum(x != y for x, y in zip(values, truth))
            flips = sum((x-y)*(a-b) < 0 for (x, a), (y, b) in combinations(zip(values, truth), 2))
            print(n, order, arm, errors, flips, values[0])
            if arm == 'A':
                assert errors and flips and values[0] == 1.
            else:
                assert errors == flips == 0 and values[0] == 0.5
