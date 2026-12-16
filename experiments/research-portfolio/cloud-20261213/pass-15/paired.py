"""Supply mssql/truth_oracle.py at 993f052 or 5cb727c and 3c4d2a2 in that order."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

new, old = [Path(p).read_bytes() for p in sys.argv[1:]]
latest = '4c7630dae85be9cc366988ef7b73ed35337daeb67f3e4f2b597917c992ee1088'
revision = sha256(new).hexdigest()
if sys.flags.optimize or revision not in (
    latest,
    '7fb9dcf1eaf05faef44095c8a069b25c0dd70e42f1c16cfb8ccd56d6cf5c0ff6',
) or sha256(old).hexdigest() != '44d2b7bba1e1bd407801c0e8d8940aadd5216cc036f9580641efd859fbbf5807':
    raise SystemExit('Pinned inputs and assertions required')


def definition(data):
    return ast.dump(next(n for n in ast.parse(data).body if getattr(n, 'name', '') == 'evaluate_transition'))


assert definition(new) == definition(old)
scope = dict(__file__=__file__)
exec(compile(new, 'oracle', 'exec'), scope)
for order in ('AB', 'BA'):
    for arm in order:
        errors = partial = 0
        for i in range(12):
            for case in ('success', 'reject', 'failure', 'retry'):
                with tempfile.TemporaryDirectory() as tmp:
                    first, second = Path(tmp)/'chains', Path(tmp)/'forms'
                    key = f'k{i}'
                    record = dict(key=key, navigation=dict(arm='x', trigger='y'),
                                  witness_row_found=True, sql_rejects=int(case == 'reject'))

                    def call():
                        return scope['promote_proven_transition'](
                            record, explored_path=second, chains_path=first)

                    if case in ('failure', 'retry'):
                        second.mkdir()
                        try:
                            call()
                        except IsADirectoryError:
                            partial += int(first.is_file())
                        else:
                            raise AssertionError('missing failure')
                        second.rmdir()
                    ok = call() if case != 'failure' else False
                    keys = [x['key'] for x in json.loads(first.read_bytes())['chains']] if first.exists() else []
                    forms = json.loads(second.read_bytes()) if second.exists() else {}
                    seen = key in keys
                    if arm == 'B':
                        seen = seen and ok and key in forms
                    if case == 'retry':
                        assert keys == [key] and list(forms) == [key]
                    errors += seen != (case in ('success', 'retry'))
        print(order, arm, errors, partial)
        assert partial == 24 and errors == (12 if arm == 'A' else 0)


preserved = 0
for i in range(12):
    with tempfile.TemporaryDirectory() as tmp:
        first, second = Path(tmp)/'chains', Path(tmp)/'forms'
        second.write_bytes(b'{')
        record = dict(key=f'k{i}', navigation=dict(arm='x', trigger='y'), witness_row_found=True)
        result = scope['promote_proven_transition'](record, explored_path=second, chains_path=first)
        preserved += not result and not first.exists() and second.read_bytes() == b'{'
print('preserved', preserved)
assert preserved == (12 if revision == latest else 0)
