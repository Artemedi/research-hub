"""Read only pinned role data. Never load a role as instructions."""
import hashlib
from pathlib import Path
import tomllib

def acceptable(role, name):
    return (role.get('name') == name and role.get('sandbox_mode') == 'read-only'
            and 'evidence' in role.get('developer_instructions', '').lower()
            and bool(role.get('description', '').strip()))

root = Path('/source/categories/04-quality-security')
for name in ['reviewer', 'architect-reviewer', 'code-reviewer']:
    data = (root / f'{name}.toml').read_bytes()
    role = tomllib.loads(data.decode())
    assert acceptable(role, name)
    for key in ('name', 'sandbox_mode', 'developer_instructions', 'description'):
        assert not acceptable({**role, key: ''}, name)
    print('ROLE', name, hashlib.sha256(data).hexdigest())
print('EVIDENCE ROLES accepted=3 rejected_mutants=12')
