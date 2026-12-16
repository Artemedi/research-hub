"""Supply the pinned directory of README JSON strings. Print only counts."""
from collections import Counter
import csv
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import random
import re
import sqlite3
import sys
import tempfile

here = Path(__file__).resolve().parent
names = next(csv.reader((here.parent/'pairs.csv').open()))[2:]
pins = {
    30: '4a8b854d0dc0d037999c2a3177617265034af72ef1136fbd7ea575079943e27e',
    19: 'c0115ff4c36b22025c84248adc9f562011e030736cc1223a576ca994dc9ad6f1',
    38: '3d9bcd43b87073fdc01569eafe7e453294c5342278a06ea58fba5ce4e4f5a09f',
    12: '7ab80828a8f2904a97d7a4130b6c3df35b53ee9a1d8b8d1711b8acf03f1f54ad',
    42: 'aad54f869e2dbaf71feb8751e552c46b6e8100437df08a0c950736850e592c42',
    39: '7aea03d3b93997c030749dc7e51518f2dd67efdae9fc0eab94b1802c70292943',
    43: '1c44283c4ae00ef359eb5e498eeb0e181679e74716294893a1824502c7c5c53a',
    13: 'dd00e48e5db544ca68a07571e60d66184a1cadcc57a08951d217a8f89aab9927',
    15: '804f5f7a69254adf3c0414d616371f301fcd5372ee7d7ef24ce9b25fde48dae7',
    37: 'f4c8873f41635f85d68c6a98204a25b86d8eb2bbacbc0a00a9abca6ab40dc85d',
}


def document(n):
    raw = (Path(sys.argv[1])/(names[n-1]+'.json')).read_bytes()
    if sys.flags.optimize or sha256(raw).hexdigest() != pins[n]:
        raise SystemExit('Pinned documents and assertions required')
    return json.loads(raw).splitlines()


def aggregates(rows):
    vals = [v for v in rows if v is not None]
    return (len(rows), len(vals), sum(vals) if vals else None, min(vals, default=None),
            max(vals, default=None), sum(vals)/len(vals) if vals else None, len(set(vals)),
            len(rows)-len(vals))


def snapshots(path, arm):
    rows = [len(line) or None for line in document(30)]
    writer = sqlite3.connect(path)
    reader = sqlite3.connect(path, isolation_level=None)
    assert writer.execute('PRAGMA journal_mode=WAL').fetchone()[0] == 'wal'
    writer.executescript('CREATE TABLE data(n INTEGER); CREATE TABLE version(v INTEGER); INSERT INTO version VALUES(0);')
    writer.executemany('INSERT INTO data VALUES(?)', [(v,) for v in rows])
    writer.commit()
    cached = generation = None
    errors = []

    def check(expected):
        nonlocal cached, generation
        current = reader.execute('SELECT v FROM version').fetchone()[0]
        if cached is None or (arm == 'B' and generation != current):
            generation = current
            cached = tuple(reader.execute('SELECT '+expr+' FROM data').fetchone()[0] for expr in
                           ('count(*)', 'count(n)', 'sum(n)', 'min(n)', 'max(n)', 'avg(n)',
                            'count(distinct n)', 'count(*)-count(n)'))
        errors.append(sum(a != b for a, b in zip(cached, aggregates(expected), strict=True)))

    reader.execute('BEGIN')
    check(rows)
    with writer:
        writer.execute('INSERT INTO data VALUES(12345)')
        writer.execute('UPDATE version SET v=v+1')
    check(rows)
    reader.commit()
    reader.execute('BEGIN')
    check(rows+[12345])
    writer.execute('DELETE FROM data')
    writer.execute('UPDATE version SET v=v+1')
    writer.rollback()
    reader.commit()
    reader.execute('BEGIN')
    check(rows+[12345])
    reader.commit()
    with writer:
        writer.execute('DELETE FROM data')
        writer.execute('UPDATE version SET v=v+1')
    reader.execute('BEGIN')
    check([])
    reader.commit()
    with writer:
        writer.executemany('INSERT INTO data VALUES(?)', [(v,) for v in rows])
        writer.execute('UPDATE version SET v=v+1')
    reader.execute('BEGIN')
    check(rows)
    reader.close()
    writer.close()
    assert errors[:2] == [0, 0] and errors[-1] == 0
    assert bool(sum(errors)) == (arm == 'A')
    print('snapshot', arm, errors)


def links(lines):
    return [(i, m[1]) for i, line in enumerate(lines) for m in re.finditer(r'\]\(([^)]+)\)', line)]


def routing(lines, arm):
    choices = list(dict.fromkeys(url for _, url in links(lines)))[:4]
    assert len(choices) == 4
    main, reserve, other, excluded = choices
    allowed = {main, reserve, other}
    modality = {main, reserve, excluded}
    for order in permutations(choices):
        for offline, expected in [(set(), main), ({main}, reserve), ({main, reserve}, None)]:
            candidates = [x for x in order if x not in offline]
            if arm == 'B':
                candidates = sorted((x for x in candidates if x in allowed & modality), key=choices.index)
            yield next(iter(candidates), None) == expected, True


def graph(lines, arm):
    for i, (src, dst) in enumerate(links(lines), 1):
        for left, right, evidence, expected in [
            (src, dst, True, i % 3 != 0), (dst, src, True, False),
            (src, dst, False, False), (src, None, True, False),
        ]:
            if arm == 'A':
                accepted = {left, right} == {src, dst}
            else:
                accepted = left == src and right == dst and evidence and i % 3 != 0
            yield accepted, expected


def recorder(lines, arm):
    tags = ('CANARY_FIXTURE_81', 'ТЕСТОВЫЙ_МАРКЕР_42')
    for line in filter(str.strip, lines):
        for tag in ('', *tags):
            for healthy in (True, False):
                payload = line+tag
                accepted = arm == 'A' or (healthy and not any(t in payload for t in tags))
                yield accepted, not tag and healthy


def steps(lines, arm):
    cases = []
    for i, line in enumerate(lines):
        if not re.search('[0-9]', line):
            continue
        base = (i, line, 'warning', 'waiting')
        changed = re.sub('[0-9]', lambda m: str((int(m[0])+1) % 10), line, count=1)
        for j, item in enumerate([base, (i, '  '+line+' ', 'warning', 'waiting'),
                                  (i, line, '', 'waiting'), (i, changed, 'warning', 'waiting'),
                                  (i, line, 'warning', 'ready')]):
            cases.append((base, item, j < 2))
    for seed in range(5):
        random.Random(seed).shuffle(cases)
        for original, received, expected in cases:
            def normalize(record):
                return tuple(' '.join(str(v).split()) for v in record)
            yield (original[0] == received[0] if arm == 'A' else
                   normalize(original) == normalize(received)), expected


for arm in 'ABBA':
    with tempfile.TemporaryDirectory() as tmp:
        snapshots(Path(tmp)/'test', arm)
for test, columns in [(routing, (19, 38)), (graph, (12, 42)), (recorder, (39, 43)), (steps, (13, 15, 37))]:
    for col in columns:
        for arm in 'ABBA':
            counts = Counter(test(document(col), arm))
            fp, fn = counts[True, False], counts[False, True]
            print(test.__name__, col, arm, sum(counts.values()), fp, fn)
            assert counts[True, True] and (fp+fn > 0 if arm == 'A' else fp+fn == 0)
