"""Supply registry, README directory and first 64 event records. No document text in output."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

registry, docs, events = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent
names = next(csv.reader((here.parent/'pairs.csv').open()))[2:]
pins = {
    41: '6a2e68bcf1fc28d86e4208c5a286cc8485b938f66aef420c3ea152b26739c33a',
    42: 'aad54f869e2dbaf71feb8751e552c46b6e8100437df08a0c950736850e592c42',
    28: '4565ff66f39353ef493e9ab8467d9c86d9b237d80e46d44e2137d82ea58a529d',
    39: '7aea03d3b93997c030749dc7e51518f2dd67efdae9fc0eab94b1802c70292943',
    40: '63c001a3697865fc9fb299969b3cbbe6759e6e229542d1c56f837d4b0f7fad71',
    21: '56648b3a3d4bce1122342a2f2185ace6f767728e6138b64c8fd326f49232ad5d',
    37: 'f4c8873f41635f85d68c6a98204a25b86d8eb2bbacbc0a00a9abca6ab40dc85d',
    3: '6b02aa6bb90db399d8a3f13a28a5cd2fb0c01aab7445b80087f7d5e73185f113',
}


def digest(raw):
    return sha256(raw).hexdigest()


def read(col):
    name = names[col-1]
    if col == 28:
        path, = registry.glob(f'projects/*/{name}/PROJECT.md')
    else:
        path = docs/(name+'.json')
    data = path.read_bytes()
    if sys.flags.optimize or digest(data) != pins[col]:
        raise SystemExit('Pinned documents and assertions required')
    return data.decode() if col == 28 else json.loads(data)


def lines(doc, count):
    selected = list(dict.fromkeys(l for l in doc.splitlines() if l.strip()))[:count]
    assert len(selected) == count
    return selected


def parse(doc):
    payload = subprocess.check_output(['pandoc', '--sandbox', '-f', 'commonmark', '-t', 'json'],
                                      input=doc, text=True, timeout=15)
    return json.loads(payload)['blocks']


def references(obj):
    if isinstance(obj, dict):
        if obj.get('t') == 'Link':
            yield obj['c'][2][0]
        for value in obj.values():
            yield from references(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from references(value)


def reva(doc, arm):
    origin = digest(doc.encode())
    for line in lines(doc, 50):
        i = doc.splitlines().index(line)
        for label, variant in enumerate([doc, doc.replace(line, line+'!', 1), 'new\n'+doc, doc+'\n']):
            ok = arm == 'A' or (digest(variant.encode()) == origin and variant.splitlines()[i] == line)
            yield ok == (label == 0)


def cues(doc, arm):
    for line in lines(doc, 50):
        title = '# '+digest(line.encode())
        for label, variant in enumerate([title, '~~~\n'+title+'\n~~~', '\\'+title, title+' extra']):
            if arm == 'A':
                accepted = '# ' in variant
            else:
                pinned = title if label == 3 else variant
                accepted = digest(variant.encode()) == digest(pinned.encode()) and any(
                    b['t'] == 'Header' for b in parse(variant))
            yield accepted == (label == 0)


def graph(doc, arm):
    baseline = Counter(references(parse(doc)))
    for line in lines(doc, 20):
        tag = digest(line.encode())
        variant = f'[one]({tag})\n\n~~~\n[two]({tag}-code)\n~~~\n\n'+doc
        if arm == 'A':
            matches = lambda s: Counter(re.findall(r'\]\(([^)]+)\)', s))
            delta = matches(variant)-matches(doc)
        else:
            observed = Counter(references(parse(variant)))
            assert not baseline-observed
            delta = observed-baseline
        yield delta == Counter({tag: 1})


def state(raw, arm):
    rows = raw.splitlines()
    objects = list(map(json.loads, rows))
    def key(item):
        return item['task_id' if arm == 'A' else 'event_id']
    index = {key(item): (i, digest(rows[i])) for i, item in enumerate(objects)}
    print('bytes', arm, len(raw), len(json.dumps(index, separators=(',', ':')).encode()))
    def recover(item, data):
        pos, checksum = index[key(item)]
        return data[pos] if digest(data[pos]) == checksum else None
    for i, item in enumerate(objects):
        yield recover(item, rows) == rows[i]
    assert recover(objects[-1], rows[:-1]+[rows[-1]+b'!']) is None


def attribution(doc, arm):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        a, b, work, absent = [base/path/'same' for path in ('a', 'b', 'work', 'absent')]
        def git(path, *args):
            return subprocess.check_output(['git', '-C', str(path), *args], text=True,
                                          stderr=subprocess.DEVNULL).strip()
        for repo in [a, b]:
            repo.mkdir(parents=True)
            git(repo, 'init', '-q')
            git(repo, '-c', 'user.email=test@example.invalid', '-c', 'user.name=local',
                'commit', '--allow-empty', '-qm', 'fixture')
        git(a, 'worktree', 'add', '--detach', str(work))
        for line in lines(doc, 12):
            for root, expected in [(a, a), (b, b), (work, a), (absent, None)]:
                if root.exists():
                    (root/'item').write_text(digest(line.encode()))
                if arm == 'A':
                    result = a if root.name == a.name else None
                elif root.is_dir():
                    common = git(root, 'rev-parse', '--path-format=absolute', '--git-common-dir')
                    result = Path(common).resolve().parent
                else:
                    result = None
                yield result == expected


def namespaces(doc, arm):
    original = lines(doc, 20)
    expected = [original.copy(), original.copy()]
    store = {}
    def key(space, i):
        return digest(original[i].encode()) if arm == 'A' else (space, i)
    for space in (0, 1):
        for i, value in enumerate(original):
            store[key(space, i)] = value
    for phase in (0, 1, 2):
        for i, value in enumerate(original):
            if phase == 1:
                expected[0][i] = store[key(0, i)] = value+'!'
            elif phase == 2:
                expected[0][i] = None
                del store[key(0, i)]
            for space in (0, 1):
                yield store.get(key(space, i)) == expected[space][i]


raw = b'\n'.join(events.read_bytes().splitlines()[:64])
if digest(raw) != '835092d4422993bedad6781c445f32e7ca50db7edef23f0ae3e651a4c40a17dd':
    raise SystemExit('Pinned journal required')
initial = digest(events.read_bytes())
for experiment, cols in [(reva, (41, 42)), (cues, (42,)), (state, (29,)), (graph, (28, 39, 40)),
                         (attribution, (21, 37, 39)), (namespaces, (3, 39))]:
    for col in cols:
        data = raw if experiment == state else read(col)
        for arm in 'ABBA':
            scores = list(experiment(data, arm))
            errors = scores.count(False)
            print(experiment.__name__, col, arm, len(scores), errors)
            assert errors > 0 if arm == 'A' else scores and not errors
assert initial == digest(events.read_bytes())
