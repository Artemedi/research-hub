"""Supply acc_clusters_emnlp.csv from 6c643d6. Write only aggregate counts."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from itertools import product
from pathlib import Path
import sqlite3
import sys

path = Path(sys.argv[1])
if sys.flags.optimize or sha256(path.read_bytes()).hexdigest() != 'e0854f1df2f3dca198d105417df70cb8832cb97230a39a0f6abad7789059b47e':
    raise SystemExit('Pinned CSV and assertions required')
with path.open(newline='', encoding='utf8') as f:
    data = [(int(r['claim_id']), r['paper_id'], int(r['year']), int(r['cluster']))
            for r in csv.DictReader(f)]
years = range(2020, 2026)
topics = sorted({t for _, _, _, t in data if t != -1})
assert len(data) == len({r[0] for r in data}) == 16576
assert len(topics) == 80 and sum(t == -1 for _, _, _, t in data) == 5980
assert len({p for _, p, _, _ in data}) == 4488
assert Counter(y for p, y in {(p, y) for _, p, y, _ in data}) == {y: 748 for y in years}


def count(rows):
    a, sets = Counter(), defaultdict(set)
    for _, paper, year, topic in rows:
        if topic != -1:
            a[topic, year] += 1
            sets[topic, year].add(paper)
    return a, Counter({k: len(v) for k, v in sets.items()})


def differences(table):
    return [table[t, y]-table[t, y-1] for t, y in product(topics, years[1:])]


db = sqlite3.connect(':memory:')
db.execute('CREATE TABLE claims(id INTEGER PRIMARY KEY, paper TEXT, yr INTEGER, topic INTEGER)')
db.executemany('INSERT INTO claims VALUES(?,?,?,?)', data)
ref = Counter({(t, y): n for t, y, n in db.execute(
    'SELECT topic,yr,count(DISTINCT paper) FROM claims WHERE topic<>-1 GROUP BY topic,yr')})
for rows in (data, data[::-1]):
    a, b = count(rows)
    assert a != ref == b and differences(b) == differences(ref)
    print('level errors', sum(a[k] != ref[k] for k in product(topics, years)),
          'delta errors', sum(x != y for x, y in zip(differences(a), differences(ref))), file=sys.stderr)
    duplicate = next(r for r in rows if r[3] != -1)
    more, same = count(rows+[duplicate])
    assert more != a and same == b
    missing = [r for r in rows if r[1] != duplicate[1]]
    assert len({r[1] for r in missing}) == 4487 and count(missing)[1] != ref
db.close()
out = csv.writer(sys.stdout, lineterminator='\n')
out.writerow(['cluster', 'year', 'claims', 'papers', 'year_total', 'change_papers'])
for t, y in product(topics, years):
    out.writerow([t, y, a[t, y], b[t, y], 748, b[t, y]-b[t, y-1] if y > 2020 else ''])
