"""Read only preselected text and synthetic manifests, without any package manager."""
import json
from pathlib import Path
import re

files = [p for p in Path('/selected').rglob('*') if p.is_file() and not p.is_symlink()]
assert files
markers = re.compile(r'package\.json|requirements\.txt|pyproject\.toml|Cargo\.toml|\.csproj', re.I)
print('EVIDENCE REFERENCES', len(files), sum(bool(markers.search(p.read_text(errors='replace'))) for p in files))
errors = [0, 0]
accepted = [0, 0]
for seed in range(5):
    name = f'fixture-{seed}'
    original = {name: '1'}
    approved = {name: '2'}
    for desired, proposed in [(True, original.copy()), (True, approved.copy()),
                              (False, {name: '3'}), (False, {**original, 'extra': '1'})]:
        before, after = [json.loads(json.dumps({'dependencies': x}))['dependencies']
                         for x in (original, proposed)]
        allowed = set(before.items()) | set(approved.items())
        for i, decision in enumerate([after.keys() == before.keys(),
                                      after.keys() == before.keys() and set(after.items()) <= allowed]):
            errors[i] += int(desired != decision)
            accepted[i] += int(decision)
print('EVIDENCE MANIFESTS', accepted, errors)
assert accepted == [15, 10] and errors == [5, 0]
