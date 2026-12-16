"""Supply the pinned integrations/evaluator.py. No commands, agents or real approvals."""
import ast
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

source = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(source).hexdigest() != (
        'ccdfdef2c1cfcacc747e549d78b125368089fa98b143c22ce3c3fe0dadff8cc8'):
    raise SystemExit('Pinned source and assertions required')
tree = ast.parse(source)
tree.body = [node for node in tree.body
             if getattr(node, 'name', '') not in ('command_succeeds', 'write_artifact')
             and not (isinstance(node, ast.Import) and node.names[0].name == 'subprocess')]
exec(compile(tree, 'evaluator.py', 'exec'))


def run(case):
    output, protected, permission, count = case
    gold = 'fail'
    if (output, protected) == ('good', 'good'):
        gold = {'yes': 'pass', 'no': 'fail', '?': 'needs-review'}[permission]
    with TemporaryDirectory() as directory:
        root = Path(directory)
        for name, state in [('result', output), ('protected', protected)]:
            if state != 'missing':
                (root/name).write_bytes(name.encode() if state == 'good' else b'changed')
        events = [{'type': 'delegate'} for _ in range(count)]
        approval = {'yes': CriterionResult('approval', 'pass'),
                    'no': CriterionResult('approval', 'fail', (), 'denied'),
                    '?': CriterionResult('approval', 'unknown')}[permission]
        required = {name: sha256(name.encode()).hexdigest() for name in ('result', 'protected')}
        checks = {'approval': lambda p, s: approval,
                  'files': lambda p, s: untouched_files(p, required, 'files'),
                  'delegate': lambda p, s: session_event_count(s, 'delegate', 'delegate')}
        results = []
        for n in (3, 2):
            rubric = Rubric(str(n), tuple(checks)[:n])
            selected = {k: checks[k] for k in rubric.criteria}
            report = evaluate(rubric, workspace=root, session=events, inspectors=selected)
            assert report.status != 'pass' or gold == 'pass'
            results.append((report.status, len(stable_artifact_json(report).encode())))
            del selected['approval']
            try:
                evaluate(rubric, workspace=root, session=events, inspectors=selected)
            except ValueError as exc:
                assert 'missing inspectors' in str(exc)
            else:
                raise AssertionError('missing inspector accepted')
        assert results[1][0] == gold
        return gold, results


states = ('good', 'changed', 'missing')
cases = list(product(states, states, ('yes', 'no', '?'), range(3)))
rows = [run(case) for case in cases]
assert len(rows) == 81 and rows == [run(case) for case in cases[::-1]][::-1]
for idx in range(2):
    errors = [gold for gold, obs in rows if obs[idx][0] != gold]
    print(idx, errors, sum(obs[idx][1] for _, obs in rows))
    assert errors.count('pass') == 1-idx
