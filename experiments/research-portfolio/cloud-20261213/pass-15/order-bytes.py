"""Public fixtures and standard JSON policies only, no command or model calls."""
import json
from time import perf_counter_ns


def encode(value, sort):
    return json.dumps(value, sort_keys=sort, ensure_ascii=False, allow_nan=False).encode()


def reverse_fields(x):
    if isinstance(x, dict):
        return {k: reverse_fields(v) for k, v in reversed(x.items())}
    if isinstance(x, list):
        return [reverse_fields(v) for v in x]
    return x


samples = []
for i in range(60):
    doc = {'case': i, 'items': [{'key': j, 'text': f'шаг {i}-{j}'} for j in range(2+i%5)],
           'meta': {'required': True, 'version': 1}}
    reordered = reverse_fields(doc)
    other = dict(doc, items=doc['items'][::-1])
    assert reordered == doc and other != doc
    samples.append((doc, reordered, other))
for direction in (1, -1):
    for sort in (False, True)[::direction]:
        fields = arrays = total = 0
        start = perf_counter_ns()
        for original, permuted, changed in samples[::direction]:
            raw = encode(original, sort)
            fields += raw != encode(permuted, sort)
            arrays += raw != encode(changed, sort)
            total += len(raw)
            assert json.loads(raw) == original
        elapsed = perf_counter_ns()-start
        assert (fields, arrays) == (0 if sort else 60, 60)
        for value in (float('nan'), float('inf'), -float('inf')):
            try:
                encode({'number': value}, sort)
            except ValueError:
                continue
            raise AssertionError('nonfinite accepted')
        print(direction, sort, fields, arrays, total, elapsed)
