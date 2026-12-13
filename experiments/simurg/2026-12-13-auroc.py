"""SYNTHETIC comparison with the frozen SIMURG evaluator."""
from itertools import product
from math import isnan

from simurg.data.evaluate import _auroc

labels = [0, 0, 1, 1]
equal = inflated = 0
for scores in product((0.0, 0.5, 1.0), repeat=4):
    pairs = list(product(scores[2:], scores[:2]))
    ties = sum(a == b for a, b in pairs)
    expected = sum((a > b) + 0.5 * (a == b) for a, b in pairs) / 4
    actual = _auroc(scores, labels)
    assert actual == _auroc(scores[::-1], labels[::-1])
    if ties:
        assert actual - expected == ties / 8
        inflated += 1
    else:
        assert actual == expected
        equal += 1
assert (equal, inflated) == (18, 63)
assert isnan(_auroc([0, 1], [1, 1]))
assert _auroc([0.5] * 4, labels) == 1.0
print(f'EVIDENCE SIMURG no_cross_ties={equal} inflated={inflated} all_tied=1.0 reference=0.5')
