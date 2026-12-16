"""Supply the verify_evidence.py added at b3bfc31. Uses only synthetic temporary files."""
import ast
from contextlib import redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
import re
import sys
import tempfile

src = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or hashlib.sha256(src).hexdigest() != '09687c31208880bea81e0a5549f314f63ef0d41cefdaf4efdedc61b1e6a6da0e':
    raise SystemExit('Pinned source and assertions required')
scope = dict(hashlib=hashlib, json=json, re=re)
tree = ast.parse(src)
for node in tree.body:
    if isinstance(node, ast.Assign) or getattr(node, 'name', '') in ('unique_keys', 'inventory', 'verify'):
        exec(compile(ast.Module([node], []), 'verify_evidence.py', 'exec'), scope)
incident, = {v.value for v in ast.walk(tree) if isinstance(v, ast.Constant)
             and isinstance(v.value, str) and v.value.startswith('INC-')}
groups = scope['GROUPS']


def trial(root, i, case, arm):
    for group in groups:
        (root/group).mkdir(parents=True)
    t = 10*i
    expected = [[i, t-1], [i, t]]
    events = [[i, t-1], [i + int(case == 'foreign'), t + int(case == 'late')]]
    raw = groups[0]+'rows.json'
    data = {scope['SUMMARY']: 'summary', groups[1]+'report': 'report',
            groups[2]+'context': 'context', raw: json.dumps(events)}
    pending = []
    if case == 'pending':
        del data[raw]
        pending.append(raw)
    for name, value in data.items():
        (root/name).write_bytes(value.encode())
    files = dict.fromkeys(data, 'local fixture')
    (root/'evidence/manifest.yaml').write_text(json.dumps(dict(incident=incident, files=files, pending=pending)))
    (root/'evidence/SHA256SUMS').write_text(''.join(
        hashlib.sha256(v.encode()).hexdigest()+'  '+k+'\n' for k, v in data.items()))
    if case == 'missing':
        (root/raw).unlink()
    if case == 'changed':
        (root/raw).write_text('[]')
    try:
        with redirect_stdout(StringIO()):
            unresolved = scope['verify'](root)
    except ValueError as exc:
        assert case in ('missing', 'changed')
        assert ('SHA-256 mismatch' if case == 'changed' else 'missing:') in str(exc)
        return False
    assert unresolved == pending
    return not unresolved and (arm == 'A' or json.loads((root/raw).read_bytes()) == expected)


for order in ('AB', 'BA'):
    for arm in order:
        counts = {}
        for case in ('full', 'pending', 'late', 'foreign', 'changed', 'missing'):
            counts[case] = 0
            for i in range(12):
                with tempfile.TemporaryDirectory() as tmp:
                    counts[case] += trial(Path(tmp), i, case, arm)
        print(order, arm, counts)
        permitted = {'full'} if arm == 'B' or '--red' in sys.argv else {'full', 'late', 'foreign'}
        assert counts == {case: 12*int(case in permitted) for case in counts}
