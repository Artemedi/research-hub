"""Different event histories, identical selected query summaries. No database access."""
from collections import defaultdict
from statistics import mean


def project(events, n):
    # All rows for each plan in these tiny histories belong to one stats interval.
    intervals = defaultdict(list)
    for query, plan, stamp, cpu in events:
        intervals[query, plan].append((stamp, cpu))
    groups = defaultdict(list)
    for (query, plan), executions in intervals.items():
        if max(t for t, _ in executions) >= 0:
            groups[query].extend((plan, t, cpu) for t, cpu in executions)
    rows = {}
    for q, values in groups.items():
        plans, times, costs = zip(*values)
        rows[q] = len(costs), sum(costs), mean(costs), min(times), max(times), len(set(plans))
    # No ties in these examples. Project the union of both Top-N lists.
    selected = set()
    for col in (0, 1):
        assert len({r[col] for r in rows.values()}) == len(rows)
        selected.update(sorted(rows, key=lambda q: rows[q][col], reverse=True)[:n])
    return {q: rows[q] for q in selected}


def actual(events):
    return sum(cpu for q, _, t, cpu in events if q == 1 and 0 <= t < 20)


# Same last completion and interval aggregate, different CPU inside [0,20).
left = [(1, 11, t, c) for t, c in zip((-2, -1, 0, 1), (10, 10, 40, 40))]
right = [(1, 11, t, c) for t, c in zip((-2, -1, 0, 1), (40, 40, 10, 10))]
assert project(left, 1) == project(right, 1) == {1: (4, 100, 25, -2, 1, 1)}
assert (actual(left), actual(right)) == (80, 20)

# Equal plan counts and all visible counters, different ID sets.
base = [(1, 11, 1, 10), (1, 22, 2, 30)]
changed = [(1, 33, 1, 10), (1, 22, 2, 30)]
assert project(base, 1) == project(changed, 1)
assert {row[1] for row in base} != {row[1] for row in changed}

for n in (1, 2, 5, 10):
    # Disjoint winners. One family has more calls, the other more CPU.
    rivals = [(100 + i, 1, 1, 1) for i in range(n) for _ in range(50 + i)]
    rivals += [(200 + i, 1, 1, 1000) for i in range(n) for _ in range(3 + i)]
    hidden = rivals + base
    assert len(project(hidden, n)) == 2 * n
    assert project(hidden, n) == project(rivals, n)
    assert (actual(hidden), actual(rivals)) == (40, 0)
    # Both single-ranking routes must preserve a target.
    for count, cpu in ((60, 1), (2, 10000)):
        visible = rivals + [(1, 11, 1, cpu)] * count
        assert project(visible, n)[1][:2] == (count, count * cpu)

print("EVIDENCE QS_PAIRS cutoff_cpu=80,20 projected=100 plan_count=2 id_change=1 hidden_cpu=40,0 N=1,2,5,10 visible_controls=8")
