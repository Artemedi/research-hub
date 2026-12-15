"""Read independent run metadata and exact output lines from stdin, emit counts."""
from collections import Counter
import json
from pathlib import Path
import sys

claims = json.loads((Path(__file__).resolve().parents[1]/'controls-15.json').read_bytes())
observations = json.load(sys.stdin)
assert len(claims) == 65 and len(observations) == 62
totals = Counter()
for i, item in enumerate(claims, 1):
    record = observations[str(item['run'])]
    lines = [s for s in item['measurements'] if s.startswith('EVIDENCE ')]
    assert lines
    if not record['available'] or not record['sha'] or not record['success']:
        totals['unavailable'] += 1
        print('incomplete', i)
        continue
    actual = Counter(record['lines'])
    sha = item['workflow_commit']
    changed = ('0' if sha[0] != '0' else '1') + sha[1:]
    for variant, commit, claimed in [('original', sha, lines), ('sha', changed, lines),
                                     ('text', sha, [lines[0]+' [negative]', *lines[1:]])]:
        totals['A '+variant] += int(record['success'])
        ok = record['success'] and commit == record['sha'] and not (Counter(claimed)-actual)
        totals['B '+variant] += int(ok)
        if variant == 'original':
            totals['lines'] += len(lines)
            totals['matched'] += sum((Counter(lines) & actual).values())
            if not ok:
                print('mismatch', i)
print(dict(totals))
assert totals['A original'] + totals['unavailable'] == 65
assert totals['B sha'] == totals['B text'] == 0
assert totals['B original'] == totals['A original']
