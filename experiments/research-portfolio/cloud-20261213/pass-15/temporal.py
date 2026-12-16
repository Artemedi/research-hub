"""Consume the four controlled MCP observations from the isolated server."""
from itertools import permutations
import json
import sys


def report(rows, version):
    output = {}
    for r in rows:
        try:
            k = r['phase'], r['replica']
            v = r['response']
            if (r['version'] != version or r['kind'] != 'live' or type(k[1]) is not bool
                    or k[0] not in ('history', 'live') or k in output
                    or v['name'] != 'work_mem' or v['unit'] != 'kB'
                    or type(r['start_ns']) is not int or type(r['finish_ns']) is not int
                    or not 0 < r['start_ns'] <= r['finish_ns']):
                return None
            output[k] = (int(v['setting']), r['start_ns'], r['finish_ns'])
        except (KeyError, ValueError, TypeError):
            return None
    if len(output) != 4 or max(output['history', b][2] for b in (True, False)) >= min(
            output['live', b][1] for b in (True, False)):
        return None
    return output


expected = {('history', False): 4096, ('history', True): 8192,
            ('live', False): 8192, ('live', True): 4096}
records = []
for line in sys.stdin:
    if line.startswith('OBSERVED '):
        records.append(json.loads(line[9:]))
    elif line.startswith('EVIDENCE '):
        print(line.strip())
assert len(records) == 4
a = b = exact_source = invalid = 0
for order in permutations(records):
    last = {r['response']['name']: r for r in order}['work_mem']
    a += int(last['response']['setting']) == expected['live', False]
    exact_source += last['phase'] == 'live' and not last['replica']
    saved = report(order, sys.argv[1])
    assert saved and {k: v[0] for k, v in saved.items()} == expected
    assert {k: v[1:] for k, v in saved.items()} == {
        (r['phase'], r['replica']): (r['start_ns'], r['finish_ns']) for r in records}
    b += 1
    for mutation in [order[1:], order+(order[0],),
                     (dict(order[0], response=dict(order[0]['response'], unit='MB')), *order[1:]),
                     tuple(dict(r, phase='live' if r['phase'] == 'history' else 'history') for r in order)]:
        assert report(mutation, sys.argv[1]) is None
        invalid += 1
assert (a, exact_source, b, invalid) == (12, 6, 24, 96)
print('EVIDENCE TEMPORAL numeric source full rejected', a, exact_source, b, invalid)
