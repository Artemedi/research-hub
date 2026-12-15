"""Small Markdown graph with explicit reference edges. No working notes."""
import json
from pathlib import PurePosixPath
import re
from statistics import median
import subprocess
from time import perf_counter_ns

notes = {f'{d}/note{i}.md' for i in range(24) for d in ('a', 'b', 'c')}
gold = {(i, f'{d}/note{i}.md') for i in range(24) for d in ('a', 'b')}
texts = []
for i in range(24):
    texts.append(f"""# Case {i}

[direct](a/note{i}.md) [[b/note{i}.md|alias]] [again](a/note{i}.md)
[[note{i}.md]] [missing](none{i}.md) `[inline](c/note{i}.md)`

~~~
[example](c/note{(i+1)%24}.md)
~~~
""")


def edges(pairs):
    found = set()
    for i, target in pairs:
        matches = [p for p in notes if PurePosixPath(p).name == target]
        if target in notes:
            found.add((i, target))
        elif len(matches) == 1:
            found.add((i, matches[0]))
    return found


def basic():
    return edges((i, target) for i, s in enumerate(texts)
                 for target in re.findall(r'\[[^\]\n]+\]\(([^)]+)\)', s))


def parse():
    raw = subprocess.run(['pandoc', '--sandbox', '--from=commonmark_x+wikilinks_title_after_pipe',
                          '--to=json'], input='\n'.join(texts), text=True, capture_output=True,
                         check=True, timeout=10)
    pairs = []
    i = -1
    for block in json.loads(raw.stdout)['blocks']:
        if block['t'] == 'Header':
            i += 1
        if block['t'] == 'Para':
            pairs.extend((i, el['c'][2][0]) for el in block['c'] if el['t'] == 'Link')
    assert i == len(texts)-1
    return edges(pairs)


times = {basic: [], parse: []}
for trial in range(12):
    for method in ([basic, parse] if trial % 2 == 0 else [parse, basic]):
        start = perf_counter_ns()
        got = method()
        times[method].append(perf_counter_ns()-start)
        score = len(got & gold), len(got-gold), len(gold-got)
        if trial == 0:
            print(method.__name__, 'TP FP FN', score)
        if method == parse:
            assert got == gold
        else:
            assert score == (24, 48, 24)
for method, values in times.items():
    print(method.__name__, 'median_us', round(median(values)/1000, 1))
