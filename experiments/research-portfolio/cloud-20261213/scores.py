"""Offline integer oracle and transaction checks on author components."""
from decimal import Decimal
from itertools import product
from pathlib import Path
import runpy
import sqlite3

score = runpy.run_path('/risk.py')['aggregate']
db_type = runpy.run_path('/audit.py')['AuditDB']
errors = {35: 0, 65: 0}
for a, b, c in product(range(21), repeat=3):
    key = 3*a+b+c
    expected = 'LOW' if key < 35 else 'MEDIUM' if key < 65 else 'HIGH'
    values = (a/20, b/20, c/20)
    observed = score(*values)
    assert abs(observed['final_score'] - key/100) < 1e-12
    if observed['level'] != expected:
        errors[key] += 1
    exact = sum(Decimal(str(v))*w for v, w in zip(values, [3, 1, 1])) / 5
    corrected = 'HIGH' if exact >= Decimal('0.65') else 'MEDIUM' if exact >= Decimal('0.35') else 'LOW'
    assert corrected == expected
print('EVIDENCE SCORES', 21**3, errors, 'decimal_errors=0')

for trial in range(2):
    path = Path('/tmp') / f'case{trial}.sqlite'
    db = db_type(path)
    for i in range(30):
        db.save_decision(i, 'Escalate for Review', 'MEDIUM', f'case{i}')
    with sqlite3.connect(path) as con:
        con.execute("CREATE TRIGGER stop BEFORE INSERT ON audit_events BEGIN SELECT RAISE(ABORT,'pause'); END")
    try:
        db.save_decision(30, 'Confirm Fraud', 'MEDIUM')
    except sqlite3.IntegrityError as exc:
        assert str(exc) == 'pause'
    else:
        raise AssertionError('missing failure')
    with sqlite3.connect(path) as con:
        for table in ('analyst_decisions', 'audit_events'):
            assert con.execute(f'SELECT transaction_id FROM {table} ORDER BY id').fetchall() == [(i,) for i in range(30)]
        con.execute('DROP TRIGGER stop')
    db_type(path).save_decision(0, 'Escalate for Review', 'MEDIUM', 'case0')
    with sqlite3.connect(path) as con:
        for table in ('analyst_decisions', 'audit_events'):
            assert con.execute(f'SELECT COUNT(*),COUNT(DISTINCT transaction_id) FROM {table}').fetchone() == (31, 30)
    assert db_type(path).counts()['escalated'] == 31
    print('EVIDENCE AUDIT', trial, 'rollback=30 replay=31 unique=30')
