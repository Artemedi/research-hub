"""Supply the verify_evidence.py added at b3bfc31. Use only ephemeral synthetic artifacts."""
import ast
from contextlib import redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
import re
import sys
import tempfile
from time import perf_counter_ns

src = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or hashlib.sha256(src).hexdigest() != '09687c31208880bea81e0a5549f314f63ef0d41cefdaf4efdedc61b1e6a6da0e':
    raise SystemExit('Pinned source and assertions required')
tree = ast.parse(src)
scope = dict(hashlib=hashlib, json=json, re=re)
for node in tree.body:
    if isinstance(node, ast.Assign) or getattr(node, 'name', '') in ('unique_keys', 'inventory', 'verify'):
        exec(compile(ast.Module([node], []), 'verify_evidence.py', 'exec'), scope)
incident, = {v.value for v in ast.walk(tree) if isinstance(v, ast.Constant)
             and isinstance(v.value, str) and v.value.startswith('INC-')}
raw, report, context = scope['GROUPS']
source, target = raw+'input.json', report+'result.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def accept(root, arm, plan):
    if (root/scope['SUMMARY']).read_text() != 'done':
        return False
    if arm == 'A':
        return True
    if any(type(json.loads((root/p).read_bytes())) is not int for p in (source, target)):
        return False
    if arm == 'B':
        return True
    with redirect_stdout(StringIO()):
        if scope['verify'](root):
            return False
    return all(digest((root/p).read_bytes()) == ref for p, ref in plan.items())


for order in ('ABC', 'CBA'):
    elapsed = {arm: [] for arm in order}
    correct = dict.fromkeys(order, 0)
    extra = dict.fromkeys(order, 0)
    for x in range(12):
        plan = {source: digest(str(x).encode()), target: digest(str(2*x+1).encode())}
        for case in ('ok', 'input', 'output', 'type'):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                for group in scope['GROUPS']:
                    (root/group).mkdir(parents=True)
                n = x + int(case == 'input')
                y = n+n+1+int(case == 'output')
                data = {source: json.dumps(n), target: json.dumps(str(y) if case == 'type' else y),
                        context+'step': 'sum', scope['SUMMARY']: 'done'}
                for name, value in data.items():
                    (root/name).write_bytes(value.encode())
                manifest = dict(incident=incident, files=dict.fromkeys(data, 'local fixture'), pending=[])
                (root/'evidence/manifest.yaml').write_text(json.dumps(manifest))
                (root/'evidence/SHA256SUMS').write_text(''.join(
                    digest(v.encode())+'  '+k+'\n' for k, v in data.items()))
                for arm in order:
                    start = perf_counter_ns()
                    decision = accept(root, arm, plan)
                    elapsed[arm].append(perf_counter_ns()-start)
                    (correct if case == 'ok' else extra)[arm] += decision
                (root/target).unlink()
                try:
                    accept(root, 'C', plan)
                except FileNotFoundError:
                    continue
                raise AssertionError('missing file not detected')
    print(order, correct, extra, {k: sorted(v)[45] for k, v in elapsed.items()})
    assert correct == dict(A=12, B=12, C=12)
    assert extra == (dict(A=0, B=0, C=0) if '--red' in sys.argv else dict(A=36, B=24, C=0))
