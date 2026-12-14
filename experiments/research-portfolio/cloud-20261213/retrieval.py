"""Text-only controls with single-term BM25, equal document lengths and chronological ties."""
from math import log


def retrieve(records, key):
    count = sum(key in record.split() for record in records)
    idf = log(1 + (len(records)-count+0.5)/(count+0.5))

    def score(record):
        tf = record.split().count(key)
        return idf * tf * 2.2 / (tf + 1.2)

    return max(records, key=score)


for repeat in range(3):
    errors = [[0]*4 for _ in range(3)]
    sizes = [0]*3
    for case in range(60):
        group = case % 4
        key = [2, 29, 99, 3][group]
        expected = [case+2, case+29, None, case+100][group]
        records = [f'key{i} {case+i}' for i in range(30)]
        if group == 3:
            records[18] = f'key3 {case+100}'
        query = f'key{key}'
        summary = records[-5:]
        augmented = [retrieve(records[:-5], query)] + summary
        for i, rows in enumerate((records, summary, augmented)):
            found = dict(r.split() for r in rows).get(query)
            errors[i][group] += int((int(found) if found else None) != expected)
            sizes[i] += len('\n'.join(rows).encode())
    print('EVIDENCE TEXT', repeat, errors, sizes)
    assert errors[0] == [0]*4 and all(e[2] == 0 for e in errors)


def ranked(history, key):
    # All matching records have equal BM25 scores in this fixed-width control.
    matches = [(version, value) for token, value, version, valid in history if token == key and valid]
    return max(matches, default=(None, None))[1]


for repeat in range(3):
    errors = [[0]*6 for _ in range(3)]
    for case in range(90):
        group = case % 4 if case < 60 else 4 + case % 2
        key = [2, 29, 99, 3, 3, 3][group]
        expected = [case+2, case+29, None, case+100, case+3, case+3][group]
        history = [(i, case+i, 1, True) for i in range(30)]
        if group >= 3:
            history[18] = (3, case+100, 0 if group == 4 else 2, group != 5)
        rows = [f'key{i} {v}' for i, v, _, _ in history]
        for i, pool in enumerate([rows[:-5], rows[:-5][::-1]]):
            q = f'key{key}'
            selected = [retrieve(pool, q)] + rows[-5:]
            found = dict(r.split() for r in selected).get(q)
            errors[i][group] += int((int(found) if found else None) != expected)
        errors[2][group] += int(ranked(history, key) != expected)
    print('EVIDENCE VERSION', repeat, errors)
    assert errors == [[0, 0, 0, 15, 0, 0], [0, 0, 0, 0, 15, 15], [0]*6]
