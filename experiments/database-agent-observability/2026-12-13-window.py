"""SYNTHETIC evidence availability test, not a model or PostgreSQL performance test."""
import hashlib
import json
from pathlib import Path
from statistics import quantiles
from time import perf_counter_ns

SCOPE = ('db1', 5432, 'app', 'capture')
START, END = 100, 110


def event(root, second, *, host='db1', port=5432, db='app', clock='capture', offset=0):
    return ((host, port, db, clock), second, offset, root)


# The snapshot can retain a directly observed blocker; a counter alone never identifies one.
histories = {
    'live': ([event('A', 110)], [event('A', 108)]),
    'ended': ([], [event('B', 104)]),
    'right': ([], [event('C', 110)]),
    'correct_skew': ([], [event('D', 112, offset=3)]),
    'multi_event': ([], [event('old', 99), event('E', 101), event('E', 109)]),
    'left': ([], [event('F', 100)]),
    'future': ([], [event('G', 111)]),
    'wrong_host': ([], [event('H', 106, host='db2')]),
    'wrong_port': ([], [event('I', 105, port=5433)]),
    'wrong_database': ([], [event('J', 103, db='archive')]),
    'unknown_clock': ([], [event('K', 108, clock='unbound')]),
    'conflict': ([], [event('L', 105), event('M', 106)]),
}


def attribute(records):
    roots = {root for scope, second, offset, root in records
             if scope == SCOPE and START < second - offset <= END}
    return next(iter(roots)) if len(roots) == 1 else None


raw = Path(__file__).with_name('2026-12-13-reference.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == '475b46495e590587a9733221769b70f063d9b6bd1503e27b8f154652dae081a7'
reference = json.loads(raw)['cases']
assert set(histories) == set(reference)
for arm in (0, 1):
    correct = wrong = abstain = missing = 0
    for name, (snapshot, history) in histories.items():
        records = snapshot + (history if arm else [])
        times = []
        for _ in range(101):
            start = perf_counter_ns()
            prediction = attribute(records)
            times.append(perf_counter_ns() - start)
            assert prediction == reference[name][arm + 1], name
        truth = reference[name][0]
        if prediction is None:
            abstain += 1
            missing += int(truth is not None)
        elif prediction == truth:
            correct += 1
        else:
            wrong += 1
        print('WINDOW', arm, name, 'p95_ns', quantiles(times, n=100, method='inclusive')[94],
              'tokens=0 api_cost=0')
    print('EVIDENCE DB synthetic', arm, 'correct', correct, 'wrong', wrong,
          'abstain', abstain, 'unresolved_known', missing)
