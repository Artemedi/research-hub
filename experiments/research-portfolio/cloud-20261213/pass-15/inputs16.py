"""Supply postgres.py, VoltAgent LICENSE and the three pinned TOML files in roadmap order."""
import ast
from collections import Counter
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import sqlite3
import sys
import tomllib

pins = [
    '5148523a993cbc8a28c710a903be3c7b793c006a8cb0fd8e418c7af85ec8ad70',
    '6d4bdc9a9cf30e7beb593475fdcdbf29f981ea6bd7923f202866145409f87b44',
    '42439d481705ad2bbec41d15b0cc89cdc6cb0405ca38972ce276c50a579237a1',
    '4ce30860bb711bb53c8f429cdffa78676d83f3a985f8a845bce56e526f99ce3d',
    'c85a522ab97824022ed79262470b469a653c8e1231057d18c512c1eb3c8e9801',
]
files = [Path(p).read_bytes() for p in sys.argv[1:]]
if sys.flags.optimize or [sha256(f).hexdigest() for f in files] != pins:
    raise SystemExit('Pinned files and assertions required')
method, = [n for n in ast.walk(ast.parse(files[0])) if isinstance(n, ast.FunctionDef) and n.name == 'get_fks']
query = ast.literal_eval(method.body[-1].value.args[0])


def project(order):
    db = sqlite3.connect(':memory:')
    db.execute('PRAGMA foreign_keys=ON')
    db.execute("ATTACH ':memory:' AS information_schema")
    local = [f'c{i}' for i in range(len(order))]
    parent = ','.join(sorted(order))
    child = ','.join(local)
    db.execute(f'CREATE TABLE p({parent}, PRIMARY KEY({parent}))')
    db.execute(f"CREATE TABLE c({child}, FOREIGN KEY({child}) REFERENCES p({','.join(order)}))")
    pairs = sorted((r[1], r[3], r[4]) for r in db.execute('PRAGMA foreign_key_list(c)'))
    db.executescript("""
        CREATE TABLE information_schema.table_constraints(constraint_name, table_schema, constraint_type);
        INSERT INTO information_schema.table_constraints VALUES('fk','s','FOREIGN KEY');
        CREATE TABLE information_schema.key_column_usage(constraint_name,table_schema,table_name,column_name);
        CREATE TABLE information_schema.constraint_column_usage(constraint_name,table_schema,table_name,column_name);
    """)
    for _, source, target in pairs:
        db.execute("INSERT INTO information_schema.key_column_usage VALUES('fk','s','c',?)", (source,))
        db.execute("INSERT INTO information_schema.constraint_column_usage VALUES('fk','s','p',?)", (target,))
    a = tuple(sorted((r[2], r[5]) for r in db.execute(query)))
    b = tuple((x, y) for _, x, y in pairs)
    db.close()
    assert b == tuple(zip(local, order))
    return a, b


assert project('a')[0] == (('c0', 'a'),)
orders = list(permutations('abcd'))
for batch in (orders, orders[::-1]):
    outputs = [project(x) for x in batch]
    a, b = map(set, zip(*outputs))
    assert len(a) == 1 and len(b) == 24
    assert all(len(set(x)-set(y)) == 12 and not set(y)-set(x) for x, y in outputs)
    print('distinct', len(a), len(b))

assert files[1].startswith(b'MIT License')
names = ['code-mapper', 'code-reviewer', 'reviewer']
for position in (1, 2):
    for arms in ('AB', 'BA'):
        for arm in arms:
            accepted = Counter()
            for i, name in enumerate(names):
                original = files[i+2]
                variants = [original, original.replace(b'developer_instructions = """',
                                                       b'developer_instructions = """changed '),
                            original.replace(b'sandbox_mode = "read-only"', b''), original+b'\n[']
                assert len(set(variants)) == 4
                for j, data in enumerate(variants):
                    ok = name in names
                    if arm == 'B':
                        try:
                            parsed = tomllib.loads(data.decode())
                            ok = (parsed.get('name') == name and parsed.get('sandbox_mode') == 'read-only'
                                  and bool(parsed.get('developer_instructions', '').strip())
                                  and sha256(data).hexdigest() == pins[i+2])
                        except tomllib.TOMLDecodeError:
                            ok = False
                    accepted[j] += ok
            print(position, arms, arm, list(accepted.values()))
            assert list(accepted.values()) == ([3]*4 if arm == 'A' else [3, 0, 0, 0])
