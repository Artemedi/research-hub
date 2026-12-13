"""Synthetic Query Store projection. All clocks are offsets, CPU is in microseconds."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sqlite3

ROOT = Path(__file__).parent
LEGACY = runpy.run_path(str(ROOT / "2026-12-13-cpu.py"))["decide"]
ANSWERS = {"unchanged", "volume", "mix", "cost"}


def project(name, start, reverse):
    after = start == 20
    key = name if after else ""
    plans = [(11, 8, 10), (22, 2, 30)]
    if key in ("cost", "cpu_only", "new_id_same_count", "partial_left", "active_right",
               "gap", "overlap", "mixed_execution_types", "no_manifest", "other_query"):
        plans[0] = (33 if key == "new_id_same_count" else 11, 8, 25)
    if key in ("volume", "exec_only"):
        plans = [(11, 16, 10), (22, 4, 30)]
    if key in ("mix", "combined"):
        plans = [(11, 2, 15 if key == "combined" else 10), (22, 8, 30)]
    if key == "reordered":
        plans.reverse()
    if key == "added":
        plans.append((33, 2, 40))
    if key == "retired":
        plans.pop()
    spans = [[start, start + 10], [start + 10, start + 20]]
    if key in ("partial_left", "partial_and_evicted"):
        spans[0][0] -= 2
    if key == "active_right":
        spans[1][1] += 2
    if key == "gap":
        spans[0][1] -= 1
    if key == "overlap":
        spans[0][1] += 1
    # query, plan, interval, execution type, count, average CPU, last completion
    rows = []
    for plan, count, cpu in plans:
        for i in range(2):
            kind = 3 if key == "mixed_execution_types" and i else 0
            rows.append((1, plan, i, kind, count // 2, cpu, spans[i][1] - 3))
    if key == "active_right":
        rows[1:2] = [(1, 11, 1, 0, 1, 10, 38), (1, 11, 1, 0, 3, 30, 39)]
    rival = {"cpu_only": (11, 1), "exec_only": (1, 500), "boundary_tie": (10, 14)}.get(key)
    if key in ("evicted_after", "partial_and_evicted") or (not after and name == "evicted_before"):
        rival = (20, 40)
    if rival:
        rows.append((2, 44, 0, 0, *rival, start + 5))
    if reverse:
        rows.reverse()
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE stats(q,p,i,k,n,c,last_time)")
        db.executemany("INSERT INTO stats VALUES (?,?,?,?,?,?,?)", rows)
        result = db.execute("""
            WITH sums AS (SELECT q, SUM(n) n, SUM(n*c) cpu FROM stats
                          WHERE last_time >= ? GROUP BY q)
            SELECT q,n,cpu,ROW_NUMBER() OVER(ORDER BY n DESC),
                   ROW_NUMBER() OVER(ORDER BY cpu DESC),
                   COUNT(*) OVER(PARTITION BY n), COUNT(*) OVER(PARTITION BY cpu)
            FROM sums""", (start,)).fetchall()
    finally:
        db.close()
    _, n, total, rn, rc, tn, tc = next(r for r in result if r[0] == 1)
    if (tn > 1 and n == max(r[1] for r in result)) or (tc > 1 and total == max(r[2] for r in result)):
        rank = "tie"
    else:
        rank = {(1, 1): "both", (1, 2): "exec", (2, 1): "cpu"}.get((rn, rc), "neither")
    selected = rank not in ("neither", "tie")
    detail = [list(row) for row in rows if row[0] == 1] if selected else []
    if key == "missing_detail":
        detail = [r for r in detail if r[1:3] != [11, 1]]
    if key == "other_query":
        for r in detail:
            r[0] = 9
    return dict(rank=rank, totals=[n, total] if selected else None,
                rows=None if key == "summary_only" else detail,
                spans=None if key == "no_manifest" else spans)


def collapse(rows):
    by_id = {}
    for _, plan, _, _, n, cpu, _ in rows:
        count, total = by_id.get(plan, (0, 0))
        by_id[plan] = count + n, total + n * cpu
    return {p: [n, Fraction(total, n)] for p, (n, total) in by_id.items()}


def decide(pair):
    if any(w["rank"] == "neither" for w in pair):
        return "not_selected"
    if any(w["rank"] == "tie" for w in pair):
        return "rank_uncertain"
    by_window = []
    for start, w in zip((0, 20), pair, strict=True):
        spans = w["spans"]
        if not spans or spans[0][0] != start or spans[-1][1] != start + 20:
            return "window_unknown"
        if any(a >= b for a, b in spans) or any(x[1] != y[0] for x, y in zip(spans, spans[1:])):
            return "window_unknown"
        rows = w["rows"]
        if not rows:
            return "no_plan_detail"
        if any(q != 1 for q, *_ in rows):
            return "scope_unknown"
        if any(r[3] != 0 for r in rows):
            return "type_unknown"
        if any(not (0 <= i < len(spans) and spans[i][0] <= last < spans[i][1])
               for _, _, i, _, _, _, last in rows):
            return "window_unknown"
        if [sum(r[4] for r in rows), sum(r[4]*r[5] for r in rows)] != w["totals"]:
            return "totals_mismatch"
        by_window.append(collapse(rows))
    old, new = by_window
    if old.keys() != new.keys():
        return "plan_set_changed"
    if old == new:
        return "unchanged"
    return LEGACY(dict(summary=[w["totals"] for w in pair], query=1),
                  dict(rows=[[d[p] for p in sorted(d)] for d in by_window], query=1)) or "multiple_factors"


def previous(pair):
    if not all(w["rows"] for w in pair):
        return None
    return LEGACY(dict(summary=[w["totals"] for w in pair], query=1),
                  dict(rows=[list(collapse(w["rows"]).values()) for w in pair],
                       query=pair[1]["rows"][0][0]))


def cases(reverse=False):
    raw = (ROOT / "2026-12-13-window-oracle.json").read_bytes()
    assert sha256(raw).hexdigest() == "b43370cdbe86b78d1137352696d29cc18b620c83db88a7f3458fc13b885780db"
    expected = json.loads(raw)["cases"]
    assert len({name for name, _, _ in expected}) == len(expected) == 24
    for name, label, rank in expected:
        pair = [project(name, start, reverse) for start in (0, 20)]
        assert pair[1]["rank"] == rank
        assert pair[0]["rank"] == ("neither" if name == "evicted_before" else "both")
        if name == "active_right":
            assert collapse(pair[1]["rows"])[11] == [8, 25]
        yield name, pair, label


def replay(reverse):
    results = {}
    for name, pair, expected in cases(reverse):
        actual = decide(pair)
        assert actual == expected, (name, expected, actual)
        results[name] = (actual, previous(pair))
    return results


if __name__ == "__main__":
    result = replay(False)
    assert result == replay(True)
    unsafe = [k for k, (label, old) in result.items() if old and label != old]
    assert set(unsafe) == {"new_id_same_count", "partial_left", "active_right", "gap",
                           "overlap", "mixed_execution_types", "no_manifest"}
    print("EVIDENCE QS", json.dumps(dict(outcomes=Counter(a for a, _ in result.values()),
                                        legacy_unsupported=unsafe, orders=2), sort_keys=True))
