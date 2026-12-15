"""Reconcile the dated inputs. A receipt is not a verdict."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

here = Path(__file__).resolve().parent
base, root = here.parent, here.parents[3]
matrix = list(csv.DictReader((base/'pairs.csv').open()))
names = list(matrix[0])[2:]
assert len(matrix) == 111 and len(names) == len(set(names)) == 45
catalog = json.loads((root/'catalog/entities.json').read_bytes())
assessments = {x['id']: x for x in catalog['assessments']}
extra = {(x['study'], x['project']): x['assessment_id']
         for x in csv.DictReader((base/'recheck.csv').open())}
pins = json.loads((base/'fingerprints-14.json').read_bytes())['heads']
runs = defaultdict(list)
for r in csv.DictReader((base/'project-checks-14.csv').open()):
    key = r['study'], r['project']
    if r['revision'] == pins.get(r['project']) and r['run'] not in ('49524101955', '49495624021'):
        runs[key].append(r['run'])
    else:
        runs[key]  # Keep a historical candidate visible even without current runs.
assert len(runs) == 101 and sum(map(bool, runs.values())) == 99

artifacts = {}
for directory in ('data', 'experiments'):
    index = (root/directory/'README.md').read_text()
    for path in re.findall(r'\]\(([^)]+\.json)\)', index):
        path = Path(path)
        if directory == 'data' and path.parts[0] != 'results':
            continue
        if not re.search('oracle|reference', path.name, re.I):
            continue
        raw = (root/directory/path).read_bytes()
        json.loads(raw)
        digest = sha256(raw).hexdigest()
        assert sha256(raw+b' ').hexdigest() != digest
        artifacts[digest] = str(Path(directory)/path)
assert len(artifacts) == 23

def check_reference(experiment, digest):
    if experiment['kind'] == 'project_benefit':
        assert digest and experiment['reference_sha256'] == digest
        return 'BENEFIT_BOUND'
    assert experiment['kind'] == 'reproduction' and experiment['reference_sha256'] is None
    assert all(r['benefit'] is None for r in experiment['runs'])
    return 'REPRODUCTION_ONLY'


out = csv.writer(sys.stdout, lineterminator='\n')
if len(sys.argv) == 1:
    out.writerow(['priority', 'study', 'portfolio_13', 'hash_13', 'experiment_binding', 'dated_pairs', 'recheck',
                  'additional', 'open_candidates', 'with_run', 'unscreened_content',
                  'prior_no_target', 'open_columns'])
counts = Counter()
for row in matrix:
    study = row['study']
    pkg = json.loads((root/'data/results'/study/'2026-12-13-paper2project.json').read_bytes())
    ref = pkg['independent_reference']
    assert ref['summary_ru'] and ref['acceptance_criteria_ru'] and pkg['frozen_plan_summary_ru']
    digest = ref['sha256']
    if digest:
        assert re.fullmatch('[a-f0-9]{64}', digest)
    binding = [check_reference(x, digest) for x in pkg['experiments']]
    assert bool(binding) == pkg['experiment_ran']
    dated = {x['project_id']: x for x in pkg['projects']}
    assert len(dated) == len(pkg['projects'])
    states = Counter()
    opened = []
    for col, project in enumerate(names, 1):
        key = study, project
        original = row[project]
        if project in dated:
            pair = dated[project]
            assert original == pair['paper2project_decision'] and pair['next_test_ru']
            source = 'dated'
            plan = (pair['limitations_ru'], pair['next_test_ru'])
        elif key in extra:
            assert original == 'RECHECK'
            assessment = assessments[extra[key]]
            assert (assessment['study_id'], assessment['project_id']) == key
            source = 'recheck'
            plan = (assessment['limitations'], assessment.get('next_test') or
                    assessment.get('next_test_reason'), assessment['review_id'])
        elif original == 'UNASSESSED' and key in runs:
            source = 'additional'
            plan = ('See queue-2026-12-14.md and project-checks-14.csv for the target mechanism.',
                    'Require independent labels and matched project baseline before measuring benefit.')
        else:
            assert original in ('UNASSESSED', 'PRIOR_NO_TARGET')
            source = original
            plan = ('No exclusion by similarity. Inspect current profile and source.',)
        states[source] += 1
        if source in ('dated', 'recheck', 'additional') and original not in (
                'NOT_APPLICABLE', 'BENEFIT_CRITERIA_MET'):
            opened.append(col)
            states['current'] += bool(runs.get(key))
        if sys.argv[1:] == [study, str(col)]:
            print(study, project, original, source, runs.get(key, []))
            print(pkg['frozen_plan_summary_ru'], ref['summary_ru'], ref['acceptance_criteria_ru'],
                  'Original constraint (recheck against latest receipts):', pkg['blocker_reason'],
                  *plan, sep='\n')
    assert sum(states[k] for k in ('dated','recheck','additional','UNASSESSED','PRIOR_NO_TARGET')) == 45
    counts.update(states)
    counts['open'] += len(opened)
    counts['studies'] += bool(opened)
    if len(sys.argv) == 1:
        out.writerow([row['priority'], study, pkg['overall_status'],
                      'MATCH' if digest in artifacts else 'UNMATCHED' if digest else 'NOT_RECORDED',
                      ' '.join(binding) or 'NO_RUN_13', states['dated'], states['recheck'], states['additional'], len(opened),
                      states['current'], states['UNASSESSED'], states['PRIOR_NO_TARGET'],
                      ' '.join(map(str, opened))])
assert (counts['dated'], counts['recheck'], counts['additional']) == (269, 59, 5)
assert counts['open'] == 300 and counts['studies'] == 103
if len(sys.argv) > 1 and (len(sys.argv) != 3 or sys.argv[1] not in {r['study'] for r in matrix}
                          or sys.argv[2] not in {str(n) for n in range(1, 46)}):
    raise SystemExit('Use: python3 -IB resume.py [study project_column_1_to_45]')
