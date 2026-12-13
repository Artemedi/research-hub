"""Read pinned author reports. No executable from the reviewed checkout is run."""
import json
import re
import subprocess
import sys
from decimal import Decimal
from statistics import median

REV = 'afd30a7f8fd2e593bbd074981e46c8034dd0a2d2'
ROOT = 'bench/2026-11-24-windows'


def read(path):
    return subprocess.check_output(['git', '-C', sys.argv[1], 'show', REV + ':' + path]).decode()


def field(pattern, body):
    value, = re.findall(pattern, body, re.MULTILINE)
    return Decimal(value)


def bounds(series, precision):
    return [str(round(f(series), precision)) for f in (min, max)]


# BENCHMARKS.md, Windows 11 v0.14.0, OS cache warm. Binary units.
summary = read('BENCHMARKS.md').split('## Summary', 1)[1].split('\n\n- **What changed', 1)[0]
for size, latency, memory, index, decimals in [
    (1, ['24.2', '25.4'], ['98', '100'], ['0.22', '0.22'], 2),
    (10, ['24.3', '24.6'], ['103', '103'], ['1.90', '1.91'], 2),
    (50, ['22.8', '24.4'], ['107', '108'], ['9.7', '9.9'], 1),
]:
    for metric, values, unit in [('Open → first screen', latency, 'ms'),
                                 ('Idle private memory', memory, 'MB'),
                                 ('Background line index |', index, 's')]:
        label = '–'.join(dict.fromkeys(values)) + ' ' + unit
        row, = [line for line in summary.splitlines() if line.startswith('| ' + metric)]
        assert row.split('|')[(1, 10, 50).index(size) + 2].strip() == label
    first, private, seconds, counts = [], [], [], set()
    for run in (1, 2, 3):
        gui, core = [read(f'{ROOT}/{kind}-random-lines-{size}g.txt-run{run}.txt')
                     for kind in ('gui', 'core')]
        lengths = [field(r'^size: .*?\((\d+) bytes\), backing: mmap', s) for s in (gui, core)]
        assert lengths[0] == lengths[1] and size * 2**30 <= lengths[0] < size * 2**30 + 1024
        counts.add(field(r'^lines: (\d+)', gui))
        counts.add(field(r'^index: .*?, (\d+) lines,', core))
        first.append(field(r'^open request -> first screen of text: ([\d.]+) ms', gui))
        private.append(field(r'^idle private memory: ([\d.]+) MB', gui))
        seconds.append(field(r'^index: ([\d.]+) s', core))
    assert len(counts) == 1
    assert bounds(first, 1) == latency and bounds(private, 0) == memory
    assert bounds(seconds, decimals) == index
    print(json.dumps(dict(gib=size, lines=int(counts.pop()), first_ms=list(map(str, first)),
                          median_ms=str(median(first)), private_mib=list(map(str, private)),
                          core_index_s=list(map(str, seconds)))))
