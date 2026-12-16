"""Public Research pair controls only. Never infer a cause from step status."""
from collections import Counter
import json
from pathlib import Path

sample = json.loads(Path(__file__).with_name('workflow-sample.json').read_bytes())
assert len(sample) == len({row[0] for row in sample}) == 17


def judge(run, jobs):
    expected = ['controls']
    if run >= 49621906342:
        expected += ['pgbot (150020)', 'pgbot (180007)']
    if run >= 49624186232:
        expected += ['rotation']
    if Counter(j[0] for j in jobs) != Counter(expected):
        return 'incomplete'
    if any(status not in ('failure', 'success') for _, status, _ in jobs):
        return 'incomplete'
    return 'failure' if any(status == 'failure' for _, status, _ in jobs) else 'success'


for direction in (1, -1):
    wrong = Counter()
    failures = Counter()
    mutations = 0
    for run, label, jobs in sample[::direction]:
        assert label in ('failure', 'success')
        baseline = next(status for name, status, _ in jobs if name == 'controls')
        wrong['A'] += baseline != label
        wrong['B'] += judge(run, jobs) != label
        if label == 'failure':
            step = next(step for name, status, step in jobs if status == 'failure')
            assert step
            failures[step] += 1
        for i, job in enumerate(jobs):
            for changed in [jobs[:i]+jobs[i+1:], jobs+[job],
                            jobs[:i]+[[job[0], 'cancelled', '']]+jobs[i+1:]]:
                assert judge(run, changed) == 'incomplete'
                mutations += 1
    print(direction, wrong, failures, mutations)
    assert wrong['B'] == 0
