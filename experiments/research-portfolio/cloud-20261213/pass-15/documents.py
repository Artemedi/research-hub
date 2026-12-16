"""Supply directory with three skill files and four historic README files, then registry-docs."""
import csv
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import sys

folder, docs = map(Path, sys.argv[1:])
if sys.flags.optimize:
    raise SystemExit('Assertions required')


def read(name, digest, current=False):
    data = (json.loads((docs/(name+'.json')).read_bytes()).encode() if current
            else (folder/(name+'.md')).read_bytes())
    assert sha256(data).hexdigest() == digest
    return data


files = {
    'insights': read('insights', 'd7d0c8f13b48a5e91dbd63a736f99720a315832914eac00382262cc5333e9fb5'),
    'research-intake': read('research-intake', 'd804fd318f4742e3152ffa1f3108e4f62586cafe09e3a232f360241ab1566542'),
    'ultrareview': read('ultrareview', '0e5c7e67dcf15fb48cb6468b8d0223ed6c5bce4768326d2359f90717547b05a6')
}
heads = {}
bodies = {}
for name, data in files.items():
    header, separator, body = data.partition(b'\n---\n')
    assert separator and body and ('name: '+name).encode() in header.splitlines()
    heads[name], bodies[name] = header+separator, body


def request(names):
    if not set(names) <= files.keys():
        return None
    return {n: heads[n]+bodies[n] for n in dict.fromkeys(names)}


full = sum(map(len, files.values()))
meta = sum(map(len, heads.values()))
for k in range(1, 4):
    sizes = []
    for group in combinations(files, k):
        want = {n: files[n] for n in group}
        assert request(group) == request(group[::-1]) == request(group*2) == want
        assert request((*group, '?')) is None
        size = meta + sum(len(bodies[n]) for n in group)
        assert size < full if k < 3 else size == full
        sizes.append(size)
    print('skills', k, full, meta, sizes)


def links(text):
    return re.findall(r'^(?:\d+\.\s+|\|\s*\d+\s*\|\s*)\[([^\]]+)\]\(([^)]+)\)', text, re.M)


def oracle(text):
    result = []
    for line in text.splitlines():
        if line.startswith('|'):
            fields = line.split('|')
            if not fields[1].strip().isdigit():
                continue
            cell = fields[2].strip()
        elif line.partition('.')[0].isdigit():
            cell = line.partition('.')[2].strip()
        else:
            continue
        if cell.startswith('[') and '](' in cell:
            result.append(tuple(cell[1:].split(')', 1)[0].split('](', 1)))
    return result


def compare(name, current, previous):
    text = read(name, current, True).decode()
    gold = oracle(text)
    assert gold and links(text) == gold
    index = set(links('\n'.join(reversed(text.splitlines()))))
    assert index == set(gold)
    assert all((label, target+'#wrong') not in index for label, target in gold)
    for offset, digest in previous:
        old = read(name+'-'+str(offset), digest).decode()
        saved = links(old)
        assert saved and saved == oracle(old)
        expected = [item for item in saved if item in gold]
        kept = [item for item in saved if item in index]
        assert expected == kept
        print(offset, 'current', len(gold), 'historical', len(saved), 'A errors',
              len(saved)-len(expected), 'B errors', 0)


projects = next(csv.reader((Path(__file__).resolve().parents[1]/'pairs.csv').open()))[2:]
compare(projects[7], '89adc5bf51e4c6b819a36147a4322e164f7c9e2419d9d6a622d1291d1565f64c', [
    (10, '905f6e07f679bc02d579d3ad275c4efff3a2dff614978ef08291fd49c1a9ee91'),
    (20, '7b58c21339527a9ba569f5cc0897064db59c9a2e8262959746c3a73de19d431f')])
compare(projects[9], '02cb57b4749cdfee4acb4ce851613e7b860eee5301d04aa3f3f31f7af03d705b', [
    (40, '8ce4ad98654ffc00d84573bcfebe7484d03185c3b2e4bcbb90cee64860b5a350'),
    (120, '5116b960393b697095b900675d529d80f7a3d897d2edeb9461ce06b9a091a8d8')])
