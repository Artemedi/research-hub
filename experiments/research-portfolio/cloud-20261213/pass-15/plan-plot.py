"""Evaluate the two EVIDENCE SERIES arrays from Actions job 153191337945."""
from copy import deepcopy
from decimal import Decimal as D
import json
import sys
import xml.etree.ElementTree as ET

tables = [[[10,13],[20,26],[30,39],[40,52],[50,65],[60,78],[70,91],[80,104],[90,117],[100,130],[110,143],[120,156]],[[10,10],[20,20],[30,30],[40,40],[50,50],[60,60],[70,70],[80,80],[90,90],[100,100],[110,110],[120,120]]]
for i, rows in enumerate(tables):
    assert rows == [[q*10, q*(13 if i == 0 else 10)] for q in range(1, 13)]
if sys.argv[1:] == ['emit']:
    print(json.dumps([dict(id=str(i), x=list(range(1, 13)), rows=rows,
                           x_label='Question', y_label='Rows') for i, rows in enumerate(tables)]))
    sys.exit()


def labels(root):
    return [t for t in root.findall('{*}text') if t.get('font-size') == '10']


def errors(root, rows):
    axes = root.findall('{*}line')
    left, top, bottom = [D(axes[0].get(a)) for a in ('x1', 'y1', 'y2')]
    assert bottom-top == 120 and D(axes[1].get('x2'))-left == 320
    expected = [n for column in zip(*rows) for n in column]
    low, high = min(expected), max(expected)
    wrong = []
    if [D(t.text) for t in labels(root)] != expected:
        wrong.append('labels')
    ticks = [D(t.text) for t in root.findall('{*}text') if t.get('text-anchor') == 'end']
    if ticks != [high, D(high+low)/2, low]:
        wrong.append('ticks')
    lines = root.findall('{*}polyline')
    assert len(lines) == 2
    for col, line in enumerate(lines):
        points = line.get('points').split()
        assert len(points) == 12
        for j, pair in enumerate(points):
            x, y = map(D, pair.split(','))
            if abs(x-left-D(320)*j/11) > D('0.5'):
                wrong.append('x')
            if abs(y-bottom+D(120)*(rows[j][col]-low)/(high-low)) > D('0.5'):
                wrong.append('y')
    return wrong


reports = json.load(sys.stdin)['reports']
assert sorted(r['id'] for r in reports) == ['0', '1']
for report in reports:
    rows = tables[int(report['id'])]
    original = ET.fromstring(report['svg'])
    faults = errors(original, rows)
    altered = deepcopy(original)
    labels(altered)[0].text = '9999'
    assert 'labels' in errors(altered, rows)
    altered = deepcopy(original)
    line = altered.findall('{*}polyline')[0]
    line.set('points', '0,9999 ' + ' '.join(line.get('points').split()[1:]))
    assert 'y' in errors(altered, rows)
    if faults:
        assert json.loads(json.dumps(rows)) == rows
    print('EVIDENCE PLOT', report['id'], 'table' if faults else 'svg',
          'labels', faults.count('labels'), 'ticks', faults.count('ticks'),
          'x', faults.count('x'), 'y', faults.count('y'))
    if sys.argv[1:] == ['absolute']:
        assert not faults, faults
        print('EVIDENCE ABSOLUTE', report['id'], 'points=24 rejected=2')
