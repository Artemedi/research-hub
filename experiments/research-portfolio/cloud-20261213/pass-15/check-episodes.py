"""Recompute paired results without reusing the SQL decision rule."""
import csv
from itertools import product
from pathlib import Path
from statistics import median

rows = list(csv.DictReader(Path(__file__).with_name('episodes.csv').open()))
cells = {(int(r['cluster']), int(r['trial']), r['first_end'], r['arm']): r for r in rows}
assert len(cells) == len(rows) == 32
for action, arm in product(('ROLLBACK', 'COMMIT'), ('reuse', 'clone')):
    subset = [cells[c, n, action, arm] for c in (1, 2) for n in range(1, 5)]
    # Only CPU exists in the independently specified second episode.
    misses = sum(r['second_answer'] != 'CPU' for r in subset)
    assert misses == (8 if (action, arm) == ('COMMIT', 'reuse') else 0)
    assert all(r['second_answer'] in ('CPU', 'WAIT') for r in subset)
    ms = median(int(r['elapsed_ns']) for r in subset) / 1e6
    wal = median(int(r['wal_bytes']) for r in subset)
    assert ms > 0 and wal >= 0
    print(action, arm, 'errors', misses, 'ms', round(ms, 3), 'WAL', wal)
