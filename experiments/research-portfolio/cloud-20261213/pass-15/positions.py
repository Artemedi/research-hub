"""Supply registry and README directory as for frontier.py. Emit only numbered columns."""
import ast
from collections import Counter, defaultdict
import csv
from pathlib import Path
import subprocess
import sys

if sys.flags.optimize or len(sys.argv) != 3:
    raise SystemExit('Use python3 -IB positions.py registry readmes')
here = Path(__file__).resolve().parent
base = here.parent
matrix = list(csv.DictReader((base/'pairs.csv').open()))
names = list(matrix[0])[2:]
extra = {(r['study'], r['project']) for r in csv.DictReader((base/'project-checks-14.csv').open())
         if r['prior_cell'] == 'UNASSESSED'}
assert len(extra) == 5
checked = ast.literal_eval(next(n.value for n in ast.parse((here/'frontier.py').read_bytes()).body
                                if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'checked'))


def run(script):
    return subprocess.run([sys.executable, '-IB', str(here/script), *sys.argv[1:], '--local'],
                          capture_output=True, check=True)


raw = run('readmes.py')
assert raw.stdout == (here/'readmes.csv').read_bytes()
ranked = {}
for line in raw.stderr.decode().splitlines():
    priority, key, *projects = line.split()
    assert key not in ranked and len(set(projects)) == len(projects)
    ranked[key] = projects
front = run('frontier.py')
assert front.stdout == (here/'frontier.csv').read_bytes()
direct = defaultdict(set)
for item in csv.DictReader((here/'coverage.csv').open()):
    if item['public_reference'].startswith('pairs.csv#'):
        assert item['project_benefit'] == 'BLOCKED'
        direct[item['study']].add(int(item['public_reference'].split('#')[1]))
actual = defaultdict(list)
for line in front.stderr.decode().splitlines():
    tag, *fields = line.split()
    state = 'B' if tag == 'BLOCKED' else 'L'
    if state == 'B':
        tag = fields.pop(0)
    key, *cols = fields
    actual[tag, key].extend((int(c), state) for c in cols)

out = csv.writer(sys.stdout, lineterminator='\n')
out.writerow(['priority', 'study', *range(1, 46)])
totals = Counter()
controls = 0
for row, summary in zip(matrix, csv.DictReader((here/'frontier.csv').open()), strict=True):
    key = row['study']
    priority = row['priority']
    assert (priority, key) == (summary['priority'], summary['study'])
    positions = checked.get(key, ())
    if isinstance(positions, int):
        positions = (positions,)
    expected = {}
    for i, name in enumerate(ranked.get(key, []), 1):
        col = names.index(name)+1
        assert row[name] == 'UNASSESSED' and (key, name) not in extra
        expected[col] = 'B' if i in positions else 'L'
    for col in direct.pop(key, ()):
        assert 1 <= col <= 45 and col not in expected
        assert row[names[col-1]] == 'UNASSESSED' and (key, names[col-1]) not in extra
        expected[col] = 'B'
    observed = actual.pop((priority, key), [])
    assert len(observed) == len(expected) and dict(observed) == expected
    cells = {}
    for col, name in enumerate(names, 1):
        original = row[name]
        dated = {'NOT_APPLICABLE': 'N', 'PRIOR_NO_TARGET': 'T', 'BENEFIT_CRITERIA_MET': 'H',
                 'UNASSESSED': 'U', 'RECHECK': 'O', 'NEEDS_PROJECT_EVIDENCE': 'O',
                 'ANALYSIS_ONLY': 'O', 'ANALYSIS_REVIEW_REQUIRED': 'O'}[original]
        cells[col] = expected.get(col, 'O' if (key, name) in extra else dated)
    counts = Counter(cells.values())
    assert (counts['O']+counts['B'], counts['U']+counts['L'], counts['L']) == tuple(
        int(summary[k]) for k in ('open', 'unassessed', 'unreviewed_leads'))
    if counts['L']:
        mutant = dict(cells)
        left = next(k for k in cells if cells[k] == 'L')
        right = next(k for k in cells if cells[k] == 'U')
        mutant[left], mutant[right] = 'U', 'L'
        assert Counter(mutant.values()) == counts
        assert {k: v for k, v in mutant.items() if v in ('B', 'L')} != expected
        controls += 1
    totals.update(counts)
    out.writerow([priority, key, *cells.values()])
assert not direct and not actual and len(matrix) == len({r['study'] for r in matrix}) == 111 and len(names) == 45
assert totals == Counter(O=300, B=71, U=4273, L=74, N=32, T=244, H=1)
print('Rows with undetected count-preserving swaps:', controls, file=sys.stderr)
