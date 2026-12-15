"""Offline screen. Supply the pinned registry checkout. Never emit profile text."""
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import re
import sys

here = Path(__file__).resolve().parent
root = here.parents[3]
hashes = json.loads((here.parent/'fingerprints-14.json').read_bytes())['card_sha256']
files = {p.parent.name: p for p in Path(sys.argv[1]).glob('projects/*/*/PROJECT.md')}
assert {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in files.items()} == hashes
cards = {r['id']: root/r['card'] for r in json.loads((root/'catalog/entities.json').read_bytes())['studies']}
rows = list(csv.DictReader((here.parent/'pairs.csv').open()))
names = list(rows[0])[2:]
assert set(names) == files.keys() and len(names) == 45
assert [r['priority'] for r in rows] == sorted(r['priority'] for r in rows)
assert len(rows) == len(cards) == 111
blocked = set('the from for and that into are with project projects research source review '
              'для или при как без это проекта проект по результаты проверка'.split())
for name in names:
    blocked.update(re.findall(r'\w+', name.casefold()))


def terms(text):
    text = re.sub(r'https?://\S+|\]\([^)]+\)|\b[0-9a-f]{7,}\b', ' ', text.casefold())
    return {t for t in re.findall(r'[^\W\d_][\w]{2,}', text) if t not in blocked}


def summary(path):
    lines = []
    for line in path.read_text().splitlines():
        if re.search(r'project.fit|cross.project|проек|применим|research →|shortlist|'
                     r'добавлен в карточки|github.com/artemedi/', line, re.I):
            break
        if 'catalog/studies' not in line:
            lines.append(line)
    return terms(' '.join(lines))


profiles = {n: terms(files[n].read_text().split('## Исследовательский профиль')[0]
                     .split('## Связанные исследования')[0]) for n in names}
df = Counter(t for doc in profiles.values() for t in doc)
weight = {t: (1 + math.log(46/(v+1)))**2 for t, v in df.items()}


def mass(tokens):
    return math.fsum(weight.get(t, 0) for t in tokens)


positive = {'BENEFIT_CRITERIA_MET', 'NEEDS_PROJECT_EVIDENCE', 'RECHECK'}
negative = {'NOT_APPLICABLE', 'PRIOR_NO_TARGET'}
out = csv.writer(sys.stdout, lineterminator='\n')
out.writerow(['priority', 'study', 'open', 'reference', 'A_hits', 'B_hits', 'A_negative',
              'B_negative', 'A_open', 'B_open', 'A_unranked', 'B_unranked'])
for row in rows:
    path = cards[row['study']]
    title, body = terms(path.read_text().splitlines()[0]), summary(path)
    scores = [{n: len(title & doc) for n, doc in profiles.items()},
              {n: mass(body & doc)/math.sqrt(mass(body)*mass(doc)) if mass(body)*mass(doc)
               else 0 for n, doc in profiles.items()}]
    tops = [sorted([n for n in names if s[n] > 0], key=lambda n: (-s[n], n))[:3] for s in scores]
    unknown = {n for n in names if row[n] == 'UNASSESSED'}
    ref = {n for n in names if row[n] in positive}
    neg = {n for n in names if row[n] in negative}
    out.writerow([row['priority'], row['study'], len(unknown), len(ref),
                  *(len(group.intersection(top)) for group in (ref, neg, unknown) for top in tops),
                  *(sum(s[n] == 0 for n in names) for s in scores)])
    if '--inspect' in sys.argv:
        print(row['study'], *(n for n in tops[1] if n in unknown), file=sys.stderr)
