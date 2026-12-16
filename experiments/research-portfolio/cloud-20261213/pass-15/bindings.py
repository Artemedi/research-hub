"""Supply stderr of frontier.py --local on a1b1e9b. Output contains no project names."""
import csv
import json
from pathlib import Path
import sys

if sys.flags.optimize:
    raise SystemExit('Assertions required')
here = Path(__file__).resolve().parent
base = here.parent
matrix = {r['study']: r for r in csv.DictReader((base/'pairs.csv').open())}
names = list(next(iter(matrix.values())))[2:]
checked = {(r['study'], r['project']) for r in csv.DictReader((base/'project-checks-14.csv').open())}


def package(study):
    assert study in matrix
    data = json.loads((here.parents[3]/'data/results'/study/'2026-12-13-paper2project.json').read_bytes())
    assert data['study_id'] == study
    return data


def matches(data, experiment, name):
    return bool(experiment['kind'] == 'project_benefit' and experiment['project_id'] == name
                and experiment['head_matches'] and experiment['source_revision']
                and experiment['source_revision'] == data['source_revision']
                and experiment['reference_sha256']
                and experiment['reference_sha256'] == data['independent_reference']['sha256']
                and experiment['runs'])


control = package('kvset')
positive, = [e for e in control['experiments'] if e['kind'] == 'project_benefit']
target = positive['project_id']
assert matches(control, positive, target)
for key in ('reference_sha256', 'source_revision', 'runs'):
    assert not matches(control, dict(positive, **{key: None}), target)
assert sum(matches(control, positive, name) for name in names) == 1
rows = []
for line in Path(sys.argv[1]).read_text().splitlines():
    if not line.startswith('P2 '):
        continue
    _, study, *cols = line.split()
    data = package(study)
    for position, col in enumerate(cols, 1):
        assert 1 <= int(col) <= len(names)
        name = names[int(col)-1]
        assert matrix[study][name] == 'UNASSESSED' and (study, name) not in checked
        experiments = data['experiments']
        a = any(e['kind'] == 'project_benefit' for e in experiments)
        b = any(matches(data, e, name) for e in experiments)
        assert not b
        rows.append((study, position, int(a), int(b), 'NO_DATED_BINDING'))
assert len(rows) == len(set(rows)) == 103
writer = csv.writer(sys.stdout, lineterminator='\n')
writer.writerow(['study', 'remaining_position_a1b1e9b', 'study_only', 'bound', 'scope'])
writer.writerows(rows)
