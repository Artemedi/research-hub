"""Supply schema/pgbot-context-1.5.0.json at 826531f. No live database."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sqlite3
import sys
from jsonschema import Draft202012Validator

source = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(source).hexdigest() != '2219364363668b57cba2c90eb03e7299e9c6b6b315605ba60aac61dc1f5c233b':
    raise SystemExit('Pinned schema and assertions required')
schema = json.loads(source)
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
cases = []
for version, flag, findings in product(('1.5.0', '1.4.0', None), (True, False, 1, 'true', None), ([], 'x')):
    server = dict(version_num=180000, version_text='test', database='lab', uptime_seconds=1,
                  extensions=[], capabilities=[])
    if flag is not None:
        server['has_pg_monitor'] = flag
    record = dict(server=server, collected_at='2026-01-01T00:00:00Z', fingerprint='fixture',
                  window={'sample_seconds': 1}, findings=findings)
    if version:
        record['schema_version'] = version
    cases.append(record)
assert len(cases) == 30 and validator.is_valid(cases[2])
for order in ('AB', 'BA'):
    for arm in order:
        accepted = {i for i, item in enumerate(cases) if validator.is_valid(item) and
                    (arm == 'A' or (item['schema_version'] == '1.5.0' and
                                    item['server']['has_pg_monitor'] is True))}
        print('schema', order, arm, sorted(accepted))
        assert accepted == ({0, 2, 10, 12} if arm == 'A' else {0})

allowed = {(1, 0, 1, 0), (1, 0, 1, 1)}
operations = ('create', 'replace', 'delete', 'restore')
expected = {(op, *bits) for op, bits in product(operations, allowed)}
for order in ('AB', 'BA'):
    for arm in order:
        db = sqlite3.connect(':memory:')
        db.execute('CREATE TABLE effects(op, grant_flag, veto, consent, reversible)')
        for op in operations:
            for grant, veto, consent, reversible in product((0, 1), repeat=4):
                if (grant and not veto and consent) or (arm == 'A' and reversible):
                    db.execute('INSERT INTO effects VALUES(?,?,?,?,?)', (op, grant, veto, consent, reversible))
        db.commit()
        effects = db.execute('SELECT * FROM effects').fetchall()
        db.close()
        assert len(effects) == len(set(effects)) and expected <= set(effects)
        errors = len(set(effects)-expected)
        print('policy', order, arm, errors)
        assert errors == (28 if arm == 'A' else 0)
