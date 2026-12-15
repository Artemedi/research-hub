"""One query and session at the same time of day in independent logs."""
from collections import Counter


def check(reverse):
    result = Counter()
    for hour in range(24):
        for kind, other in [('single', None), ('day', (2, 'a')), ('origin', (1, 'b')),
                            ('duplicate', (1, 'a')), ('unknown', (None, 'a'))]:
            # Labels exist before the observed projections. Missing day could
            # conceal another legitimate match, so the oracle requires abstention.
            truth = 10 if kind in ('single', 'day', 'origin') else None
            instant = f'{hour:02}:00:00.101'
            rows = [(10, 1, 'a', 7, instant)]
            if other:
                rows.append((11, *other, 7, instant))
            if reverse:
                rows.reverse()
            coarse = [r for r in rows if r[3:] == (7, instant)]
            matching = [r for r in coarse if r[1:3] == (1, 'a')]
            complete = all(None not in row[1:] for row in coarse)
            for name, candidates in [('A', coarse), ('B', matching if complete else [])]:
                actual = candidates[0][0] if len(candidates) == 1 else None
                if actual != truth:
                    result[name+' miss' if actual is None else name+' false'] += 1
                result[name+' answers'] += actual is not None
            result['trials'] += 1
    assert result == {'trials': 120, 'A answers': 24, 'A miss': 48, 'B answers': 72}
    return result


if __name__ == '__main__':
    first = check(False)
    assert first == check(True)
    print(first)
