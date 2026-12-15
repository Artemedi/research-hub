"""Generate controlled time series or independently check the rendered coordinates."""
from decimal import Decimal as D
import json
import math
import sys
import xml.etree.ElementTree as ET

regular = [0, 10, 20]
tables = [(regular, [[i], [2*i], [3*i]]) for i in (1, 10, 100, 1000, 10000, 1000000)]
tables += [([0, 1, 20], [[1], [2], [3]]), ([0, 10, 10], [[1], [2], [3]]),
           (regular, [[10], [None], [30]]), (regular, [[1, 10], [2, 20], [3, 30]]),
           (regular, [[0], [1], [4]]), (regular, [[5], [5], [5]])]
eligible = {0, 1, 2, 3, 4, 5, 10}
original = json.dumps(tables)


def convert(x, rows):
    if not (x[2]-x[1] == x[1]-x[0] > 0):
        return None
    if any(len(r) != 1 or type(r[0]) not in (int, float) or not math.isfinite(r[0]) for r in rows):
        return None
    if len({r[0] for r in rows}) == 1:
        return None
    micros = [D(str(r[0]))*1000000 for r in rows]
    if any(n != int(n) or not 0 <= n < 2**53 for n in micros):
        return None
    return [[int(n)] for n in micros]


for invalid in [math.inf, -math.inf, math.nan, '1', 0.0000001]:
    assert convert(regular, [[1], [invalid], [2]]) is None
requests = {}
fallback = {}
for idx, (x, raw) in enumerate(tables):
    seconds = [[None if v is None else v/1000000 for v in row] for row in raw]
    candidate = convert(x, seconds)
    assert (candidate is not None) == (idx in eligible)
    for arm, rows in [('A', seconds), ('B', candidate)]:
        if rows is None:
            fallback[idx] = json.loads(original)[idx]
            continue
        key = arm+str(idx)
        requests[key] = dict(id=key, x=x, rows=rows, x_label='Offset (s)',
                             y_label='Duration (s)' if arm == 'A' else 'Duration (us)')
assert json.dumps(tables) == original
assert len(fallback) == 5 and all(v == list(tables[k]) for k,v in fallback.items())
if sys.argv[1:] == ['emit']:
    print(json.dumps(list(requests.values()), allow_nan=False))
    sys.exit()

reports = json.load(sys.stdin)['reports']
assert sorted(r['id'] for r in reports) == sorted(requests)
for report in reports:
    key = report['id']
    x, raw = tables[int(key[1:])]
    root = ET.fromstring(report['svg'])
    lines = root.findall('{*}line')
    left, top, bottom = [D(lines[0].get(a)) for a in ('x1','y1','y2')]
    assert bottom-top == 120 and D(lines[1].get('x2'))-left == 320
    text = root.findall('{*}text')
    values = [t.text for t in text if t.get('font-size') == '10']
    ticks = [t.text for t in text if t.get('text-anchor') == 'end']
    points = [[tuple(map(D, p.split(','))) for p in line.get('points').split()]
              for line in root.findall('{*}polyline')]
    series = list(zip(*raw))
    nums = [v for col in series for v in col if v is not None]
    low, high = min(nums), max(nums)
    factor = 1000000 if key[0]=='A' else 1
    errors = []
    if len(nums) != sum(map(len, raw)):
        errors.append('missing')
    if [D(t)*factor for t in values] != nums:
        errors.append('labels')
    if [D(t)*factor for t in ticks] != [high, D(high+low)/2, low]:
        errors.append('ticks')
    if len(points) != len(series) or any(len(col) != len(x) for col in points):
        errors.append('size')
    elif high != low:
        for i,col in enumerate(points):
            for j,(px,py) in enumerate(col):
                if abs(px-left-D(320)*(x[j]-x[0])/(x[-1]-x[0])) > D('0.5'):
                    errors.append('x')
                v = series[i][j]
                if v is not None and abs(py-bottom+D(120)*(v-low)/(high-low)) > D('0.5'):
                    errors.append('y')
    print('EVIDENCE SVG', key, ','.join(sorted(set(errors))) or 'exact')
