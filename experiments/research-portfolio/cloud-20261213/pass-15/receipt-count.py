"""Offline selector. Only aggregate counts leave the workspace."""
import json
from pathlib import Path
import sys
import time

prior, fresh = [json.loads(Path(p).read_bytes()) for p in sys.argv[1:]]
assert len(prior) == 62 and set(prior) == set(fresh)
cases = []
for run, observation in sorted(prior.items()):
    assert observation['available'] and observation['success']
    value = len(observation['lines'])
    sha = observation['sha']
    assert [sha, value] == fresh[run]
    for row, expected in [([value], 0), ([value+1], None), ([value, value], None), ([str(value)], None)]:
        cases.append((run, sha, row, expected))


def choose(row, run, sha, check, requested):
    options = [i for i, v in enumerate(row) if type(v) is int]
    if len(options) != 1:
        return None
    i = options[0]
    if check and (not run or run != requested or fresh.get(run) != [sha, row[i]]):
        return None
    return i


for reverse in (False, True):
    for check in ((True, False) if reverse else (False, True)):
        corrected = rejected = wrong = 0
        start = time.perf_counter_ns()
        for run, sha, row, expected in cases[::-1 if reverse else 1]:
            actual = choose(row, run, sha, check, run)
            wrong += actual != expected
            corrected += actual == expected == 0
            rejected += actual is None
        print('receipt', reverse, check, corrected, rejected, wrong, time.perf_counter_ns()-start)
        assert (corrected, rejected, wrong) == ((62, 186, 0) if check else (62, 124, 62))
runs = sorted(prior)
for i, run in enumerate(runs):
    sha, value = fresh[run]
    for bad, commit in [(None, sha), (runs[i-1], sha), (run, sha+'0')]:
        assert choose([value], bad, commit, True, run) is None
    assert choose([value], run, sha, True, runs[i-1]) is None
print("negative", 4*len(runs))
