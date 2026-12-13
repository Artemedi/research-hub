"""Read Git objects without loading or running any skill."""
import json
import subprocess
import sys
from pathlib import PurePosixPath

BASE = '10c799ee69bcdb10b82836403d1531bfcc3d9d24'
SECOND = 'd5ed5688df08e230961657a6d1886e1df2f1d8ff'
PREFIX = 'https://raw.githubusercontent.com/google/skills/main/'


def git(*args):
    return subprocess.check_output(['git', '-C', sys.argv[1], *args])


def inventory(rev):
    found = {}
    for entry in git('ls-tree', '-r', '-z', rev, 'skills').decode().split('\0'):
        if not entry.endswith('/SKILL.md'):
            continue
        meta, path = entry.split('\t', 1)
        mode, kind, oid = meta.split()
        assert mode in ('100644', '100755') and kind == 'blob'
        found[path] = oid
    return found


rows = json.loads(git('show', BASE + ':index.json'))['skills']
base, second = inventory(BASE), inventory(SECOND)
paths = set()
for row in rows:
    assert row['entrypoint'].startswith(PREFIX)
    path = row['entrypoint'][len(PREFIX):]
    assert PurePosixPath(path).parent.name == row['name'] and path in base
    paths.add(path)
assert len(rows) == len(paths) == len({row['name'] for row in rows}) == 220
assert paths == base.keys()
missing = paths - second.keys()
changed = {p for p in paths & second.keys() if base[p] != second[p]}
added = second.keys() - paths
assert (len(missing), len(changed), len(added)) == (0, 210, 14)
print('EVIDENCE GoogleSkills index=220 resolved=220 changed=210 unchanged=10 added=14')
