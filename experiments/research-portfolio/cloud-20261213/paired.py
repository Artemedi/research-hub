"""Offline cross-checks. The upstream CSV is data only."""
import csv
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

data = Path('/input.csv')
analyse = runpy.run_path('/archive/drift/2026-11-14-step-a-prevalence.py')['analyse']
result = analyse(data)
assert result == json.loads(Path('/frozen.json').read_bytes())
assert result['source']['sha256'] == 'e0854f1df2f3dca198d105417df70cb8832cb97230a39a0f6abad7789059b47e'
db = sqlite3.connect(':memory:')
db.execute('create table labels (paper, year integer, cluster integer)')
with data.open(newline='') as f:
    rows = csv.DictReader(f)
    db.executemany('insert into labels values (?,?,?)',
                   ((r['paper_id'], r['year'], r['cluster']) for r in rows))
assert db.execute('select count(distinct paper),count(*),sum(cluster=-1) from labels').fetchone() == (4488, 16576, 5980)
sizes = dict(db.execute('select year,count(distinct paper) from labels group by year'))
counts = {(str(c), y): n for c, y, n in db.execute(
    'select cluster,year,count(distinct paper) from labels where cluster!=-1 group by cluster,year')}
assert set(result['clusters']) == {c for c, y in counts}
assert len(sizes) == 6 and len(result['clusters']) == 80
for c, cluster in result['clusters'].items():
    for y, size in sizes.items():
        n = counts.get((c, y), 0)
        assert cluster['papers_by_year'][str(y)] == n
        assert cluster['paper_prevalence_by_year'][str(y)] == round(n / size, 6)
with data.open(newline='') as f:
    header, *body = csv.reader(f)
test = Path('/tmp/control.csv')
with test.open('w', newline='') as f:
    csv.writer(f).writerows([header, *reversed(body)])
reordered = analyse(test)
assert reordered['clusters'] == result['clusters']
assert reordered['source']['sha256'] != result['source']['sha256']
with test.open('a', newline='') as f:
    csv.writer(f).writerow(body[0])
try:
    analyse(test)
except AssertionError as err:
    assert 'duplicate claim_id' in str(err)
else:
    raise AssertionError('duplicate accepted')
print('EVIDENCE DRIFT cells=480 duplicate=rejected permutation=equal')
