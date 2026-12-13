"""Hold all visible per-window and per-plan totals fixed. Vary only the joint cells."""
from collections import Counter


def observe(events):
    by_window, by_plan, joint = Counter(), Counter(), Counter()
    for window, plan, cpu in events:
        by_window[window] += cpu
        by_plan[plan] += cpu
        joint[window, plan] += cpu
    return by_window, by_plan, joint


def experiment():
    signatures = set()
    for avg in range(1, 40):
        # Five executions per plan in each window, all completed, one query.
        means = ((avg, 40 - avg), (40 - avg, 20 + avg))
        events = [(w, p, means[w][p]) for w in (0, 1) for p in (0, 1) for _ in range(5)]
        windows, plans, cells = observe(events)
        assert Counter((w, p) for w, p, _ in events) == {(0, 0): 5, (0, 1): 5, (1, 0): 5, (1, 1): 5}
        assert windows == {0: 200, 1: 300} and plans == {0: 200, 1: 300}
        signatures.add((cells[1, 0] - cells[0, 0], cells[1, 1] - cells[0, 1]))
    assert len(signatures) == 39 and all(a + b == 100 for a, b in signatures)
    assert {(100, 0), (0, 100), (-100, 200)} <= signatures
    print("EVIDENCE QS_JOINT histories=39 visible_summaries=1 distinct_contributions=39 delta_us=100")


if __name__ == "__main__":
    experiment()
