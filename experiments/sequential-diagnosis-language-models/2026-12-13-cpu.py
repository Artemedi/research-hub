"""Synthetic two-window CPU accounting. Scripted policies, no SQL or model calls."""
from collections import Counter
from fractions import Fraction


def totals(rows):
    return [sum(n for n, _ in rows), sum(n * cpu for n, cpu in rows)]


def fixtures():
    for scale in (1, 2, 5, 10, 25):
        old = [[8 * scale, 10], [2 * scale, 30]]
        mix = [[2 * scale, 10], [8 * scale, 30]]
        cost = [[8 * scale, 25], [2 * scale, 30]]
        assert totals(mix) == totals(cost) == [10 * scale, 260 * scale]
        for kind, new, expected in (
            ("volume", [[16 * scale, 10], [4 * scale, 30]], "volume"),
            ("mix", mix, "mix"), ("cost", cost, "cost"),
            ("combined", [[2 * scale, 15], [8 * scale, 30]], None),
            ("missing", mix, None), ("scope", cost, None),
            ("truncated", mix, None), ("budget", cost, None),
        ):
            summary = [totals(old), totals(new)]
            # Independent per-execution expansion, no weighted formula.
            for rows, pair in zip((old, new), summary):
                samples = [value for count, value in rows for _ in range(count)]
                assert pair == [len(samples), sum(samples)]
            detail = dict(rows=[old, new], query=2 if kind == "scope" else 1)
            if kind == "truncated":
                detail["rows"][1] = new[:1]
            yield dict(summary=summary, query=1), None if kind == "missing" else detail, kind != "budget", expected


def decide(summary, detail):
    if not detail or detail["query"] != summary["query"]:
        return None
    old, new = detail["rows"]
    if len(old) != len(new) or [totals(old), totals(new)] != summary["summary"]:
        return None
    # Positions represent stable plan identities across complete, equal windows.
    n0, n1 = [row[0] for row in summary["summary"]]
    changed = []
    if n0 != n1:
        changed.append("volume")
    if any(Fraction(a[0], n0) != Fraction(b[0], n1) for a, b in zip(old, new)):
        changed.append("mix")
    if any(a[1] != b[1] for a, b in zip(old, new)):
        changed.append("cost")
    return changed[0] if len(changed) == 1 else None


def baseline(summary):
    (n0, t0), (n1, t1) = summary["summary"]
    return "cost" if t1 * n0 > t0 * n1 else "volume"


def tally(prediction, expected):
    if prediction is None:
        return "abstain" if expected is None else "miss"
    return "correct" if prediction == expected else "false"


def accounting():
    counts = [Counter(), Counter()]
    for summary, detail, budget, expected in fixtures():
        for arm, answer in enumerate((baseline(summary), decide(summary, detail if budget else None))):
            counts[arm][tally(answer, expected)] += 1
    assert counts == [{"correct": 10, "false": 30}, {"correct": 15, "abstain": 25}]
    print("EVIDENCE CPU", [dict(c) for c in counts])


if __name__ == "__main__":
    accounting()
