"""Compare assessment inputs, never infer a verdict from a changed digest."""
from collections import Counter
import csv
from io import StringIO
import json
from pathlib import Path
import re
import sys

here = Path(__file__).resolve().parent
pins = json.loads((here / 'fingerprints-14.json').read_bytes())
cards = pins['card_sha256']
catalog = json.loads((here.parents[2] / 'catalog/entities.json').read_bytes())
assert set(cards) == {row['id'] for row in catalog['projects']}
assert all(re.fullmatch('[a-f0-9]{64}', digest) for digest in cards.values())
assert all(re.fullmatch('[a-f0-9]{40}', rev) for rev in pins['heads'].values())
assessments = {row['id']: row for row in catalog['assessments']}
out = StringIO()
writer = csv.writer(out, lineterminator='\n')
writer.writerow(['study', 'project', 'input', 'basis', 'comparison'])
counts = Counter()
prefixes = json.loads((here / 'card-basis-14.json').read_bytes())
used = set()
for row in sorted(catalog['current_assessments'], key=lambda x: (x['study_id'], x['project_id'])):
    project = row['project_id']
    source = assessments[row['assessment_id']]
    original = source['project_card_sha256']
    state = 'UNKNOWN' if not original else 'SAME' if original == cards[project] else 'CHANGED'
    if state == 'CHANGED':
        key = project + '@' + source['project_revision']
        item = prefixes[key]
        used.add(key)
        assert item['full_sha256'] == original
        if item['old_prefix'] == item['current_prefix']:
            state = 'SAME_PREFIX'
    writer.writerow([row['study_id'], project, 'CARD', row['assessment_id'], state])
    counts['CARD', state] += 1
assert used == set(prefixes)
with (here/'project-checks-14.csv').open() as source:
    for row in csv.DictReader(source):
        project = row['project']
        state = 'SAME' if row['revision'] == pins['heads'][project] else 'CHANGED'
        writer.writerow([row['study'], project, 'CODE', row['run'], state])
        counts['CODE', state] += 1
target = here/'freshness-14.csv'
assert sys.argv[1:] in ([], ['--write'])
if sys.argv[1:]:
    target.write_bytes(out.getvalue().encode())
elif target.read_bytes() != out.getvalue().encode():
    raise SystemExit('Assessment inputs changed')
print(dict(counts))
