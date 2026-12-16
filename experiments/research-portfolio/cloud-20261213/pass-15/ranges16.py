"""Supply the README JSON strings for columns 8, 15, 39 in this order."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

inputs = [Path(p).read_bytes() for p in sys.argv[1:]]
if sys.flags.optimize or [sha256(data).hexdigest() for data in inputs] != [
    'b37301e366169da055f7ef58ddb93d5adc84b6b007c30aeaa0e72f482aab52ef',
    '804f5f7a69254adf3c0414d616371f301fcd5372ee7d7ef24ce9b25fde48dae7',
    '7aea03d3b93997c030749dc7e51518f2dd67efdae9fc0eab94b1802c70292943',
]:
    raise SystemExit('Pinned documents and assertions required')
docs = {n: json.loads(raw).splitlines() for n, raw in zip((8, 15, 39), inputs)}


def ranges(lines):
    pairs = ['\n'.join(lines[i:i+2]) for i in range(len(lines)-1)]
    freq = Counter(pairs)
    for i, quote in enumerate(pairs):
        if freq[quote] != 1 or not all(s.strip() for s in lines[i:i+2]):
            continue
        j = i+8 if i+9 < len(lines) else i-8
        assert j >= 0
        changed = quote[:-1] + ('!' if quote[-1] != '!' else '?')
        yield [(i, i+2, quote), (j, j+2, quote), (i, i+1, quote), (i, i+2, changed)]


def claims(lines):
    for i, line in enumerate(lines):
        if not re.search('[0-9]', line):
            continue
        changed = re.sub('[0-9]', lambda m: str((int(m[0])+1) % 10), line, count=1)
        yield [(i, i+1, text) for text in
               (line, changed, line+' AND extra', 'NOT '+line, ' '+line+' ')]


for build, cols in [(ranges, (15, 39)), (claims, (8, 15, 39))]:
    for col in cols:
        lines = docs[col]
        cases = list(build(lines))
        assert cases
        for order in ('AB', 'BA'):
            for arm in order:
                accepted, queued = set(), set()
                for k, group in enumerate(cases):
                    for j, (first, end, quote) in enumerate(group):
                        source = '\n'.join(lines[first:end])
                        if arm == 'B':
                            match = quote == source
                        elif build is ranges:
                            match = 0 <= first < end <= len(lines) and quote in '\n'.join(lines)
                        else:
                            match = source in quote
                        (accepted if match else queued).add((k, j))
                originals = {(k, 0) for k in range(len(cases))}
                assert originals <= accepted and len(accepted | queued) == sum(map(len, cases))
                assert not accepted & queued
                assert (accepted == originals) == (arm == 'B')
                print(build.__name__, col, order, arm, len(originals), len(accepted-originals), len(queued))
