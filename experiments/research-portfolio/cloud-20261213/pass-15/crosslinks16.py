"""Supply the pinned registry. Emit only per-study aggregates and numbered U/L hits."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

if sys.flags.optimize:
    raise SystemExit('Assertions required')
here = Path(__file__).resolve().parent
pins = json.loads((here.parent/'fingerprints-14.json').read_bytes())['card_sha256']
names = next(csv.reader((here.parent/'pairs.csv').open()))[2:]
cards = json.loads((here.parents[3]/'catalog/entities.json').read_bytes())['studies']
rows = list(csv.DictReader((here/'positions.csv').open()))
ids = {r['id'] for r in cards}
assert ids == {r['study'] for r in rows} and len(ids) == len(rows) == 111
paths = {p.parent.name: p for p in Path(sys.argv[1]).glob('projects/*/*/PROJECT.md')}
assert {k: sha256(v.read_bytes()).hexdigest() for k, v in paths.items()} == pins
assert len(names) == len(paths) == 45


def links(tree):
    if isinstance(tree, dict):
        if tree.get('t') == 'Link':
            yield tree['c'][2][0]
        for v in tree.values():
            yield from links(v)
    elif isinstance(tree, list):
        for v in tree:
            yield from links(v)


def oracle(text):
    tree = json.loads(subprocess.check_output(
        ['pandoc', '--sandbox', '-f', 'gfm', '-t', 'json'], input=text, text=True, timeout=15))
    result = set()
    for url in links(tree):
        parsed = urlsplit(url)
        parts = parsed.path.strip('/').split('/')
        if parsed.hostname != 'github.com' or parts[:3] != ['Artemedi', 'research-hub', 'blob']:
            continue
        if parts[4:-1] in (['studies'], ['catalog', 'studies']) and parts[-1].endswith('.md'):
            result.add(parts[-1][:-3])
    return result & ids


def exact(text):
    visible = re.sub(r'(?ms)^(```|~~~)[^\n]*\n.*?^\1[^\n]*$', '', text)
    visible = re.sub(r'`[^`\n]*`', '', visible)
    return ids & set(re.findall(
        r'\]\(<?https://github\.com/Artemedi/research-hub/blob/[^/]+/(?:catalog/)?studies/([^/#? )]+)\.md(?=[>#?)])',
        visible))


url = 'https://github.com/Artemedi/research-hub/blob/main/studies/kvset.md'
fixture = f'[yes]({url})\n\n[no]({url.replace("kvset", "kvset-other")})\n\n`[no]({url.replace("kvset", "reva")})`'
assert oracle(fixture) == exact(fixture) == {'kvset'}
profiles = [paths[n].read_text() for n in names]
answers = list(map(oracle, profiles))
predictions = list(map(exact, profiles))
totals = Counter()
out = csv.writer(sys.stdout, lineterminator='\n')
out.writerow(['priority', 'study', 'targets', 'substring_fp', 'substring_fn', 'exact_errors', 'U', 'L'])
for row in rows:
    key = row['study']
    truth = {i for i, ids_here in enumerate(answers, 1) if key in ids_here}
    a = {i for i, text in enumerate(profiles, 1) if key in text.casefold()}
    b = {i for i, ids_here in enumerate(predictions, 1) if key in ids_here}
    assert truth == b, (key, truth ^ b)
    totals.update(row[str(i)] for i in truth)
    out.writerow([row['priority'], key, len(truth), len(a-truth), len(truth-a), len(truth ^ b),
                  *(' '.join(str(i) for i in sorted(truth) if row[str(i)] == s) for s in ('U','L'))])
print(totals, file=sys.stderr)
