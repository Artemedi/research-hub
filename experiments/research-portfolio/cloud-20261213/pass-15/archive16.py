"""Supply execution.py and store.py from src/paper2project at c3bbe09. No checkout executed."""
import ast
from contextlib import contextmanager
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tarfile
import tempfile

if sys.flags.optimize:
    raise SystemExit('Assertions required')
scope = dict(contextmanager=contextmanager, hashlib=hashlib, json=json, os=os, Path=Path, stat=stat)
inputs = {}
for path, name, pin in zip(sys.argv[1:], ('execution.py', 'store.py'), (
        '7009cea3cc8fba659368878d56c07f9d50cb5cbe5751cf48ad230a7615370dfb',
        '32825a241adbd367dafb27494ebb67171030696933374c745fdb6efab1054b42'), strict=True):
    inputs[name] = data = Path(path).read_bytes()
    assert hashlib.sha256(data).hexdigest() == pin
    for node in ast.parse(data).body:
        if isinstance(node, ast.Assign) and node.targets[0].id in ('MAX_TREE_FILES', 'MAX_TREE_BYTES'):
            exec(compile(ast.Module([node], []), name, "exec"), scope)
        if isinstance(node, ast.FunctionDef) and node.name in (
                'tree_hash', 'bounded_tree', 'file_digest', 'regular_file', 'digest', 'dumps'):
            exec(compile(ast.Module([node], []), name, 'exec'), scope)
digest = scope['digest']


def contents(data):
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as tar:
        result = {}
        for file in tar:
            assert file.isfile() and file.name not in result
            result[file.name] = tar.extractfile(file).read()
        return result


for order in ('AB', 'BA'):
    saved = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = dict(PATH=os.environ['PATH'], HOME=tmp, GIT_CONFIG_NOSYSTEM='1', GIT_ATTR_NOSYSTEM='1',
                   GIT_AUTHOR_DATE='2001-01-01T00:00:00Z', GIT_COMMITTER_DATE='2001-01-01T00:00:00Z')

        def git(*args):
            return subprocess.check_output(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                                            *args], cwd=root, env=env)

        git('init', '-q', '--template=')
        for name, data in inputs.items():
            (root/name).write_bytes(data)
        for variant in ('clean', 'dirty', 'ignore', 'subst', 'new'):
            if variant == 'dirty':
                (root/'store.py').write_bytes(inputs['store.py'] + b'\n')
            if variant == 'ignore':
                (root/'store.py').write_bytes(inputs['store.py'])
                (root/'.gitattributes').write_text('store.py export-ignore\n')
            if variant == 'subst':
                (root/'.gitattributes').write_text('store.py export-subst\n')
                (root/'store.py').write_bytes(inputs['store.py'] + b'\n# $Format:%H$\n')
            if variant == 'new':
                (root/'.gitattributes').unlink()
                (root/'store.py').write_bytes(inputs['store.py'] + b'\n# revision\n')
            if variant != 'dirty':
                git('add', '-A')
                git('commit', '-qm', variant)
            revision = git('rev-parse', 'HEAD').decode().strip()
            oracle = {}
            for row in git('ls-tree', '-rz', revision).split(b'\0')[:-1]:
                meta, path = row.split(b'\t')
                oracle[path.decode()] = git('cat-file', 'blob', meta.split()[-1].decode())
            for arm in order:
                if arm == 'A':
                    tree = scope['tree_hash'](root)['sha256']
                else:
                    tar = git('archive', '--format=tar', revision)
                    pin = digest(tar)
                    assert digest(tar[:-1] + bytes([tar[-1] ^ 1])) != pin
                    matches = digest(tar) == pin and contents(tar) == oracle
                    assert matches == (variant not in ('ignore', 'subst'))
                    saved.append((tar, pin, oracle, matches))
            if variant == 'clean':
                baseline = tree, pin
            if variant in ('dirty', 'new'):
                assert tree != baseline[0] and (pin == baseline[1]) == (variant == 'dirty')
            print(order, variant, 'bytes', len(tar), 'commit content', matches)
    assert not root.exists()
    assert sum(digest(tar) == pin and contents(tar) == oracle for tar, pin, oracle, _ in saved) == 3
