"""Supply the 64 pinned events and src/paper2project/execution.py at c3bbe09."""
import ast
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

if sys.flags.optimize:
    raise SystemExit('Assertions required')
data = b'\n'.join(Path(sys.argv[1]).read_bytes().splitlines()[:64])
assert sha256(data).hexdigest() == '835092d4422993bedad6781c445f32e7ca50db7edef23f0ae3e651a4c40a17dd'
events = [json.loads(x)['event_type'] for x in data.splitlines()]
env = {'BLOCKED_TOOL_UNAVAILABLE', 'TOOL_LIMIT_BLOCKED'}
for order in (events, events[::-1]):
    a = [e for e in order if 'BLOCKED' in e]
    b = [e for e in order if e not in env and e == 'MODEL_REFUSAL']
    assert len(a) == 2 and set(a) == env and not b
    print('environment flags', len(a), 'explicit MODEL_REFUSAL', len(b))

src = Path(sys.argv[2]).read_bytes()
assert sha256(src).hexdigest() == '7009cea3cc8fba659368878d56c07f9d50cb5cbe5751cf48ad230a7615370dfb'
scope = dict(math=math, ARMS=('baseline', 'candidate'))
for f in ast.parse(src).body:
    if isinstance(f, ast.FunctionDef) and f.name in {
            'strict_equal', 'extract', 'matches', 'number', 'paired_guard', 'validate_paired_guard', 'score'}:
        exec(compile(ast.Module([f], []), 'execution.py', 'exec'), scope)

# Expected counts, total, excess cost, A and B verdicts.
cases = [(9, 9, 18, 0, True, True), (8, 8, 16, 0, False, False),
         (7, 11, 18, 0, True, False), (10, 7, 17, 0, True, False),
         (9, 9, 18, 1, True, False), (9, 9, 18, 0, False, False),
         (9, 9, 18, 0, False, False)]
for order in ('AB', 'BA'):
    for variant in order:
        accepted = 0
        for budget in range(100, 112):
            for i, (x, y, total, extra, a, b) in enumerate(cases):
                expected = {'baseline': dict(answer=8, refusal=8, total=16, cost=budget),
                            'candidate': dict(answer=x, refusal=y, total=total, cost=budget+extra)}
                metrics = {k: dict(name=k, path=k, expected={arm: v[k] for arm, v in expected.items()})
                           for k in expected['baseline']}
                guards = [dict(metric=k, direction='lower_is_better' if k == 'cost' else 'higher_is_better',
                               unit='absolute', max_regression=0) for k in ('answer', 'refusal', 'cost')]
                for guard in guards:
                    scope['validate_paired_guard'](guard, metrics[guard['metric']])
                plan = dict(kind='project_benefit', metrics=list(metrics.values()),
                            benefit=dict(metric='total', direction='increase', min_delta=1, guards=guards))
                arms = {k: dict(result=dict(v), exit_code=0, timed_out=False, error=None) for k, v in expected.items()}
                candidate = arms['candidate']
                candidate['result']['total'] = x+y
                if i == 5:
                    del candidate['result']['cost']
                candidate['timed_out'] = i == 6
                _, reproduced, benefit = scope['score'](plan, arms)
                assert reproduced == (i < 5)
                decision = reproduced and benefit['delta'] >= 1 if variant == 'A' else benefit['met']
                assert decision is (a if variant == 'A' else b)
                accepted += decision
        print(order, variant, 'accepted', accepted, 'of 84')
