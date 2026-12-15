"""Offline citation stress test. Only aggregate counts leave the reader."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys


def measure(lines, reverse):
    counts = Counter(lines)
    cases = [(i, s) for i, s in enumerate(lines) if s.strip() and counts[s] == 1]
    assert cases and len(lines) > 1
    absent = 'absent'
    while absent in lines:
        absent += '-'
    errors = [0, 0, 0]
    misses = [0, 0, 0]
    checks = Counter()
    for i, s in cases[:: -1 if reverse else 1]:
        claims = [(0, 0, i, s), (0, 0, (i+1) % len(lines), s),
                  (1, 0, i, s), (0, 1, i, s), (0, 0, i, absent)]
        for kind, (doc, version, pos, quote) in enumerate(claims):
            actual = kind == 0
            for votes in product([0, 1], repeat=3):
                majority = sum(votes) >= 2
                accepted = [majority, majority and quote in lines,
                            majority and (doc, version) == (0, 0) and lines[pos] == quote]
                checks['claims'] += 1
                checks['majority'] += majority
                if majority and not actual:
                    checks['unanimous' if sum(votes) == 3 else 'split'] += 1
                for j, decision in enumerate(accepted):
                    errors[j] += decision and not actual
                    misses[j] += actual and not decision
    n = len(cases)
    assert errors == [16*n, 12*n, 0] and misses == [4*n]*3
    assert checks['unanimous'] == 4*n and checks['split'] == 12*n
    return n, dict(checks), errors, misses


if __name__ == '__main__':
    data = (Path(sys.argv[1]).read_text().splitlines() if len(sys.argv) > 1
            else ['alpha', 'beta', '', 'gamma', 'gamma', 'delta'])
    result = measure(data, False)
    assert result == measure(data, True)
    print(result)
