"""Supply tools/coverage_factory.py at cf747fd. Optional --red checks baseline against the strict oracle."""
import ast
from hashlib import sha256
import math
from pathlib import Path
import re
import sys
from typing import Any

src = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(src).hexdigest() != '6b4bf67e5e387b5fae4eb55409f8debdcec5f461e5a1ba2efcff7dfc64662519':
    raise SystemExit('Pinned source and assertions required')
scope = dict(Any=Any, re=re)
for node in ast.parse(src).body:
    if isinstance(node, ast.FunctionDef) and node.name in ('check_anti_hardcode_diff', 'evaluate_hard_gate'):
        exec(compile(ast.Module([node], []), 'coverage_factory.py', 'exec'), scope)
gate = scope['evaluate_hard_gate']
groups = ('var_neg_pass', 'var_create_pass', 'var_update_pass', 'var_delete_pass')


def recorded(row, ledger):
    return (row.keys() == ledger.keys()
            and all(type(v) is type(ledger[k]) and math.isfinite(v) and v == ledger[k]
                    for k, v in row.items())
            and row['var_total_pass'] == sum(row[k] for k in groups))


def reference(n, advanced=True):
    # Count distinct successful events in the fixture, independent of the submitted report.
    levels = (n+4, n+3, n+2, n+int(advanced))
    events = [(level, j) for level, count in enumerate(levels, 1) for j in range(count)]
    ops = {(kind, j) for j in range(n) for kind in groups}
    return {**{'l'+str(k): sum(level == k for level, _ in events) for k in range(1, 5)},
            **{group: sum(kind == group for kind, _ in ops) for group in groups},
            'var_total_pass': len(ops), 'sql_rejects': 0, 'gaps_count': 3, 'accounted_pct': 50.0}


def cases(n, study):
    base = dict(l1=n+4, l2=n+3, l3=n+2, l4=n, accounted_pct=50.0, gaps_count=3,
                sql_rejects=0, var_total_pass=4*n, **dict.fromkeys(groups, n))
    gain = dict(base, l4=n+1)
    if study == 'integrity':
        missing = gain.copy()
        del missing['sql_rejects']
        # The independent fixture records one gain, except for the unchanged run.
        return base, [
            (gain, reference(n), {}, True),
            (missing, reference(n), {}, False),
            (dict(gain, var_total_pass=4*n+1), reference(n), {}, False),
            (dict(gain, accounted_pct=math.nan), reference(n), {}, False),
            (gain, reference(n, False), {}, False),
            (gain, reference(n), dict(tests_ok=False), False),
            (gain, reference(n), dict(reverted_ok=False), False)]
    return base, [
        (gain, None, {}, True),
        (dict(base, gaps_count=2), None, {}, True),
        (dict(base, var_create_pass=n+1, var_delete_pass=n-1), None, {}, False),
        (dict(gain, gaps_count=4), None, {}, False),
        (base.copy(), None, {}, False),
        (dict(gain, l3=n+1), None, {}, False),
        (dict(gain, sql_rejects=1), None, {}, False)]


errors = []
for study in ('integrity', 'progress'):
    for order in ('AB', 'BA'):
        for arm in order:
            good = extra = missed = 0
            for n in range(1, 13):
                base, trials = cases(n, study)
                for row, ledger, flags, expected in trials:
                    accepted = gate(base, row, **flags)['passed']
                    if arm == 'B':
                        if study == 'integrity':
                            accepted = accepted and recorded(row, ledger)
                        else:
                            accepted = (accepted and row['gaps_count'] <= base['gaps_count']
                                        and all(row[k] >= base[k] for k in groups))
                    good += accepted and expected
                    extra += accepted and not expected
                    missed += expected and not accepted
            print(study, order, arm, good, extra, missed)
            assert good == (12 if study == 'integrity' else 24) and not missed
            if arm == 'A':
                errors.append(extra)
            else:
                assert not extra
if '--red' in sys.argv:
    assert not any(errors), errors
else:
    assert errors == [48, 48, 24, 24]
