"""State retention probe, no model or external input."""
from hashlib import sha256
import json


def pack(events):
    return json.dumps(events, separators=(',', ':')).encode()


def evaluate(events):
    active = {}
    for key, version in events:
        if version is None:
            active.pop(key, None)
        else:
            active[key] = version
    return active


for repeat in range(3):
    errors, sizes = [0]*3, [0]*3
    for case in range(30):
        expected = {'rev': case+1, 'last': case, **{'s'+str(j % 6): j for j in range(113, 119)}}
        if case % 3:
            expected['pending'] = case
        journal = [('pending', case), ('rev', case), ('cancel', case), ('cancel', None)]
        journal += [('s'+str(j % 6), j) for j in range(4, 119)]
        journal[20] = ('rev', case+1)
        if not case % 3:
            journal[50] = ('pending', None)
        journal.append(('last', case))
        original = sha256(pack(journal)).digest()
        for index, variant in enumerate([journal, journal[-16:], list(dict(journal).items())]):
            errors[index] += int(evaluate(variant) != expected)
            sizes[index] += len(pack(variant))
        assert original == sha256(pack(journal)).digest() and len(journal) == 120
    print('EVIDENCE STATE', repeat, errors, sizes)
    assert errors == [0, 30, 0] and sizes[2] < sizes[0]
