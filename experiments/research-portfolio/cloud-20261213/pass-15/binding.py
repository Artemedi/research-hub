"""Offline smoke-suite identity check, supply checkout 13fa0c910c75d9e3b79c758bcba473a6406e008c."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

root = Path(sys.argv[1])
src = root/'src/sequential_rca'
suite = root/'cases/smoke-suite.json'
cases = [root/'examples/one_sanitized_case.json'] + [
    root/f'cases/synthetic/case-00{i}.json' for i in range(2, 7)]
module = src/'state.py'
if sys.flags.optimize:
    raise SystemExit("Assertions required")
assert sha256(b''.join(p.read_bytes() for p in sorted([module, suite, *cases]))).hexdigest() == (
    'a0acbac16fd2cffcf1aaaceac417e6bf89b0719fcc92c832510314274a726a00')
assert [(suite.parent/r['case']).resolve() for r in json.loads(suite.read_bytes())['cases']] == [
    p.resolve() for p in cases]
tree = ast.parse((src/'evaluate.py').read_bytes())
verify, = [f for f in tree.body if getattr(f, 'name', '') == 'verify_report']
guard = verify.body[0]
assert isinstance(guard, ast.If) and isinstance(guard.body[0], ast.Raise)
assert ast.unparse(guard.test) == (
    "report.get('case_id') != case.id or report.get('snapshot_hash') != case.snapshot_hash")
state = runpy.run_path(str(module))


def replay(path):
    raw = json.loads(path.read_bytes())
    original = state['Case'].parse(raw)
    variants = [raw, dict(reversed(raw.items())), dict(raw, brief=raw['brief']+'!'),
                dict(raw, metadata=dict(raw['metadata'], provenance=raw['metadata']['provenance']+'!')),
                dict(raw, engine_version=raw['engine_version']+'!'),
                dict(raw, engine='unknown'), dict(raw, extra=True)]
    texts = list(map(json.dumps, variants))
    texts.append('{"id":' + json.dumps(raw['id']) + ',' + texts[0][1:])
    observed = []
    for data in texts:
        try:
            case = state['Case'].parse(state['parse_json'](data))
        except state['ValidationError']:
            observed.append((False, False))
        else:
            same = case.id == original.id
            observed.append((same, same and case.snapshot_hash == original.snapshot_hash))
    assert observed == [(True, True)]*2 + [(True, False)]*3 + [(False, False)]*3
    return observed, len(original.snapshot_hash.encode())


first = [replay(p) for p in cases]
assert first == [replay(p) for p in reversed(cases)][::-1]
print('A B', [sum(pair[i] for rows, _ in first for pair in rows) for i in range(2)],
      'total', sum(len(rows) for rows, _ in first), 'hash bytes', sum(n for _, n in first))
