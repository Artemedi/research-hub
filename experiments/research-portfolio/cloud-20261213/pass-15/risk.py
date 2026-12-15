"""Verify the final Chartli polylines on the common risk scale."""
from decimal import Decimal as D
import json
import sys
import xml.etree.ElementTree as ET


def valid(rows, units=('points', 'points')):
    return units == ('points', 'points') and all(
        len(row) == 2 and all(type(v) in (int, float) and 0 <= v <= 100 for v in row)
        for row in rows)


def eligible(rows):
    return valid(rows) and all(min(c) == 0 and max(c) == 100 for c in zip(*rows))


for bad in (None, float('nan'), -1, 101):
    assert not valid([[0, bad]])
assert not valid([[0, 1]], ('points', 'fraction'))
tables = [
    [[0, 100], [25, 75], [75, 25], [100, 0]],
    [[100, 100], [50, 50], [0, 0], [30, 70]],
    [[0, 50], [25, 50], [50, 50], [100, 50]],
    [[20, 40], [40, 50], [50, 70], [60, 80]],
    [[0, 75], [10, 85], [20, 95], [25, 100]],
    [[0, 40], [40, 60], [60, 80], [80, 100]],
]
assert [i for i, t in enumerate(tables) if eligible(t)] == [0, 1]
if sys.argv[1:] == ['emit']:
    print(json.dumps([dict(id=str(i), rows=t, x=[0, 1, 2, 3], x_label='Day',
                           y_label='Risk (points)') for i, t in enumerate(tables)]))
    sys.exit()

reports = json.load(sys.stdin)['reports']
assert sorted(r['id'] for r in reports) == list('012345')
admitted = []
fallback = {}
for r in reports:
    i = int(r['id'])
    rows = tables[i]
    root = ET.fromstring(r['svg'])
    axis = root.findall('{*}line')
    left, top, bottom = [D(axis[0].get(a)) for a in ('x1', 'y1', 'y2')]
    assert bottom-top == 120 and D(axis[1].get('x2'))-left == 320
    lines = root.findall('{*}polyline')
    assert len(lines) == 2
    wrong = 0
    for col, line in enumerate(lines):
        points = line.get('points').split()
        assert len(points) == 4
        for j, p in enumerate(points):
            x, y = map(D, p.split(','))
            wrong += (abs(x-left-D(320)*j/3) > D('0.5') or
                      abs(y-bottom+D(120)*rows[j][col]/100) > D('0.5'))
    print('EVIDENCE RISK', i, 'wrong', wrong, 'of 8', 'admit', eligible(rows))
    if eligible(rows):
        assert wrong == 0
        admitted.append(i)
    else:
        fallback[i] = json.loads(json.dumps(rows, allow_nan=False))
assert sorted(admitted) == [0, 1] and fallback == dict(enumerate(tables[2:], 2))
