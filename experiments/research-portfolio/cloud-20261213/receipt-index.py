"""Append-only evidence overlay for selected project-specific checks from December 14 onward."""
import csv
from io import StringIO
import json
from pathlib import Path
import re
import sys

here = Path(__file__).resolve().parent
with (here/'pairs.csv').open() as source:
    matrix = {r['study']: r for r in csv.DictReader(source)}
coverage = {line.split(']')[0][3:]: line for line in (here/'coverage.md').read_text().splitlines()
            if line.startswith('| [')}
assert len(matrix) == 111 and matrix.keys() == coverage.keys()
rows = set()


def record(study, project, revision, run, scope):
    assert re.fullmatch('[0-9a-f]{40}', revision) and type(run) is int and run > 0
    assert path.name in coverage[study]
    row = (matrix[study]['priority'], study, project, matrix[study][project], scope, revision, run, path.name)
    assert row not in rows
    rows.add(row)


for path in sorted(here.glob('*-14.json')):
    report = json.loads(path.read_bytes())
    if report.get('project') and report.get('checks'):
        for check in report['checks']:
            record(check['study'], report['project'], report['revision'], report['run'], 'REPLAY')
    if path.name == 'manifest-14.json':
        for item in report['projects']:
            record('package-hallucination-rule-files', item['project'], item['revision'], item['run'], 'STATIC_ONLY')
    if path.name == 'selection-14.json':
        record('transferable-tool-selection', report['project'], report['revision'], report['run'], 'CONTROL')
    if path.name == 'current-14.json':
        record('dsh-creator-mode', report['project'], report['revision'], report['run'], 'CONTROL')
    if path.name == 'prefix-14.json':
        record('remory', 'bitvec-dsh', report['project'], report['run'], 'CPU_HELPER')
    if path.name in ('temporal-14.json', 'order-14.json', 'product-14.json'):
        study = {'temporal': 'mcp-toolbox-postgres', 'order': 'toolgrad', 'product': 'vaultui'}[path.stem.split('-')[0]]
        record(study, report['project'], report['revision'], report['run'],
               'STATIC_ONLY' if study == 'vaultui' else 'CONTROL')
    if path.name in ('inventory-14.json', 'recheck-14.json'):
        for key, studies in [('wiki', ['postgresql-19-ga-2026', 'postgresql-2026-11-minor-releases',
                                        'memory-centric-continual-learning']),
                             ('rrsi', ['rrsi']), ('agent_error_dataset', ['agent-error-dataset']),
                             ('runtime', ['agent-error-dataset']),
                             ('harness', ['agent-error-dataset']), ('veriharness', ['veriharness'])]:
            if key in report:
                sub = report[key]
                for study in studies:
                    record(study, sub['project'], sub['revision'], sub['run'], 'CONTROL')

path = here / 'controls-15.json'
for item in json.loads(path.read_bytes()):
    assert re.fullmatch('[0-9a-f]{40}', item['workflow_commit'])
    assert any(line.startswith('EVIDENCE ') for line in item['measurements'])
    record(item['study'], item['project'], item['revision'], item['run'], item['scope'])

out = StringIO()
writer = csv.writer(out, lineterminator='\n')
writer.writerow(['priority','study','project','prior_cell','scope','revision','run','receipt'])
writer.writerows(sorted(rows))
target = here/'project-checks-14.csv'
assert sys.argv[1:] in ([], ['--write'])
if sys.argv[1:]:
    target.write_bytes(out.getvalue().encode())
elif target.read_bytes() != out.getvalue().encode():
    raise SystemExit('Stale project receipt index')
print('receipts', len(rows), 'distinct pairs', len({r[1:3] for r in rows}))

# Reconcile the additional queue against pinned inputs without promoting partial tests.
heads = json.loads((here / 'fingerprints-14.json').read_bytes())['heads']
out = StringIO()
writer = csv.writer(out, lineterminator='\n')
writer.writerow(['priority', 'study', 'project', 'assessment_id', 'pinned_revision',
                 'matching_scope_run', 'other_revision_runs'])
seen = set()
with (here/'recheck.csv').open() as source:
    for item in csv.DictReader(source):
        study, project = item['study'], item['project']
        assert matrix[study][project] == 'RECHECK' and (study, project) not in seen
        assert item['priority'] == matrix[study]['priority']
        seen.add((study, project))
        pin = heads.get(project, '')
        hits = [r for r in sorted(rows) if r[1:3] == (study, project)]
        current = [f'{r[4]}@{r[6]}' for r in hits if r[5] == pin]
        old = [str(r[6]) for r in hits if r[5] != pin]
        writer.writerow([item['priority'], study, project, item['assessment_id'], pin,
                         ' '.join(current), ' '.join(old)])
assert seen == {(s, p) for s, row in matrix.items() for p, state in row.items() if state == 'RECHECK'}
target = here/'recheck-progress-15.csv'
if sys.argv[1:]:
    target.write_bytes(out.getvalue().encode())
elif target.read_bytes() != out.getvalue().encode():
    raise SystemExit('Stale recheck progress')

# Same order as pairs.csv. A blank is an absent receipt, never a verdict.
projects = list(next(iter(matrix.values())))[2:]
assert len(set(projects)) == 45
by_pair = {}
for priority, study, project, _, scope, revision, run, _ in sorted(rows):
    assert project in projects and priority == matrix[study]['priority']
    if heads.get(project) == revision:
        by_pair.setdefault((study, project), []).append(f'{scope}@{run}')

out = StringIO()
writer = csv.writer(out, lineterminator='\n')
writer.writerow(['priority', 'study', *projects])
for study, row in matrix.items():
    writer.writerow([row['priority'], study,
                     *(' '.join(by_pair.get((study, p), [])) for p in projects)])
target = here/'evidence-matrix-15.csv'
if sys.argv[1:]:
    target.write_bytes(out.getvalue().encode())
elif target.read_bytes() != out.getvalue().encode():
    raise SystemExit('Stale evidence matrix')
