"""Verify the intake decisions at the dated 0055f44 matrix. No repository names."""
from collections import Counter
import csv
from pathlib import Path
import sys

if sys.flags.optimize:
    raise SystemExit('Assertions required')
here = Path(__file__).resolve().parent
matrix = list(csv.DictReader((here/'positions.csv').open()))
entries = list(csv.DictReader((here/'blocked16.csv').open()))
registered = {(r['priority'], r['study'], int(r['column'])): r['resume_requires'] for r in entries}
assert len(registered) == len(entries) and all(r['status'] == 'BLOCKED' for r in entries)
assert all(condition.strip() for condition in registered.values())
expected = set()
shifts = displaced = 0
for row in matrix:
    key = row['priority'], row['study']
    cols = [i for i in range(1, 46) if row[str(i)] == 'L']
    if not cols:
        continue
    package = here.parents[3]/'data/results'/key[1]/'2026-12-13-paper2project.json'
    assert package.is_file()
    expected.update((*key, i) for i in cols)
    if len(cols) > 1:
        shifts += 1
        by_offset = dict(enumerate(cols))
        for j, remaining in enumerate(cols[1:]):
            displaced += by_offset[j] != remaining
            assert (*key, remaining) in registered
assert expected == set(registered)
assert Counter(p for p, _, _ in expected) == {'P1': 8, 'P2': 66}
assert shifts > 0 and displaced > 0
for p, k, i in expected:
    replacement = next(j for j in range(1, 46) if (p, k, j) not in expected)
    modified = expected - {(p, k, i)} | {(p, k, replacement)}
    assert len(modified) == len(registered) and modified != set(registered)
print('entries', len(entries), 'multi', shifts, 'offset errors', displaced, 'mutations', len(expected))
