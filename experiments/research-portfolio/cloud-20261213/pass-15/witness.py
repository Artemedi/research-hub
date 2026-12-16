"""Supply mssql/truth_oracle.py at 3c4d2a2. No external connections."""
from hashlib import sha256
from pathlib import Path
import sqlite3
import sys
import tempfile

source = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(source).hexdigest() != '44d2b7bba1e1bd407801c0e8d8940aadd5216cc036f9580641efd859fbbf5807':
    raise SystemExit('Pinned source and assertions required')
scope = {}
exec(compile(source, 'truth_oracle.py', 'exec'), scope)
journal = [('commit', True), ('rollback', False), ('other_key', False),
           ('other_value', False), ('idle', False), ('reject', False)]


def replay(path, action, key, arm):
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE target(id INTEGER PRIMARY KEY, v INTEGER CHECK(v>0))')
    value = 100 + key
    rec = dict(pre_ok=True, opened_window=True, submitted=True, target_table='target')
    if action != 'idle':
        try:
            changed = db.execute('INSERT INTO target VALUES(?, ?)', (
                key + int(action == 'other_key'),
                -1 if action == 'reject' else value + int(action == 'other_value')))
            rec['tables_mutated'] = {'target': changed.rowcount}
        except sqlite3.IntegrityError:
            assert action == 'reject'
            rec['sql_rejects'] = 1
    if action == 'rollback':
        db.rollback()
    else:
        db.commit()
    db.close()
    signal = scope['evaluate_transition'](rec)['verdict']
    if arm == 'A':
        return signal
    reader = sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)
    observed = reader.execute('SELECT v FROM target WHERE id=?', (key,)).fetchone()
    reader.close()
    return signal and observed == (value,)


with tempfile.TemporaryDirectory() as tmp:
    for order in ['AB', 'BA']:
        for arm in order:
            errors = []
            for action, expected in journal:
                count = 0
                for i in range(12):
                    path = Path(tmp)/f'{order}-{arm}-{action}-{i}'
                    count += replay(path, action, i, arm) != expected
                errors.append(count)
            print(order, arm, errors)
            assert errors == ([0, 12, 12, 12, 0, 0] if arm == 'A' else [0]*6)
