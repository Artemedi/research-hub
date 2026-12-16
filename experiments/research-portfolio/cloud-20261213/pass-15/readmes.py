"""Supply registry, then directory of JSON strings named <repository>.json."""
import csv
from contextlib import redirect_stdout
import io
import json
import math
from pathlib import Path
import re
import runpy
import sys

here = Path(__file__).resolve().parent
buffer = io.StringIO()
with redirect_stdout(buffer):
    base = runpy.run_path(str(here/'screen.py'))
assert buffer.getvalue() == (here/'screen.csv').read_text()
names = base['names']
extra = {(r['study'], r['project']) for r in csv.DictReader(
    (here.parent/'project-checks-14.csv').open()) if r['prior_cell'] == 'UNASSESSED'}
assert len(extra) == 5
docs = {}
for path in sorted(Path(sys.argv[2]).glob('*.json')):
    name = path.stem
    if name == 'project-registry':
        continue
    assert name in names
    content = json.loads(path.read_bytes())
    assert isinstance(content, str) and content.strip()
    docs[name] = base['terms'](' '.join(line for line in content.splitlines()
        if not re.search(r'research-hub|paper2project|связанные исследования|/studies/', line, re.I)))
assert len(docs) == 37
rotated = dict(zip(docs, list(docs.values())[1:] + list(docs.values())[:1]))
mass = base['mass']


def score(query, document):
    norm = mass(query)*mass(document)
    return mass(query & document)/math.sqrt(norm) if norm else 0


def rank(order, profile, readme):
    scores = {n: (profile[n]+readme.get(n, profile[n]))/2 for n in order}
    return sorted((n for n in scores if scores[n]), key=lambda n: (-scores[n], n))[:3]


out = csv.writer(sys.stdout, lineterminator='\n')
out.writerow(['priority', 'study', 'open', 'with_doc', 'reference', 'a', 'b', 'shift',
              'negative_a', 'negative_b', 'lost', 'new_open'])
for row, historic in zip(base['rows'], csv.DictReader(io.StringIO(buffer.getvalue())), strict=True):
    study = row['study']
    query = base['summary'](base['cards'][study])
    profile = {n: score(query, d) for n, d in base['profiles'].items()}
    assert rank(names, profile, {}) == rank(names, profile, profile)
    sets = []
    for source in ({}, docs, rotated):
        values = {n: score(query, d) for n, d in source.items()}
        selected = rank(names, profile, values)
        assert selected == rank(reversed(names), profile, values)
        sets.append(set(selected))
    a, b, shifted = sets
    ref = {n for n in names if row[n] in base['positive']}
    neg = {n for n in names if row[n] in base['negative']}
    opened = {n for n in names if row[n] == 'UNASSESSED' and (study, n) not in extra}
    assert (len(ref & a), len(neg & a)) == (int(historic['B_hits']), int(historic['B_negative']))
    out.writerow([row['priority'], study, len(opened), len(opened & docs.keys()), len(ref),
                  *(len(ref & group) for group in sets), len(neg & a), len(neg & b),
                  len((a-b) & ref), len((b-a) & opened)])
    if '--local' in sys.argv and (b-a) & opened:
        print(row['priority'], study, *sorted((b-a) & opened), file=sys.stderr)
