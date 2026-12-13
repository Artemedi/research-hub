"""Synthetic catalog, no connection to a database."""
import pandas as pd
from auto_ontology.catalog.normalize import normalize_columns, normalize_tables

columns = pd.DataFrame([
    ('sales', 'orders', 'id', '1', 'NO'),
    ('sales', 'orders', 'note', '2', 'YES'),
    ('audit', 'orders', 'id', '1', None),
    ('audit', 'orders', 'note', '2', False),
], columns=['table_schema', 'table_name', 'column_name', 'ordinal_position', 'is_nullable'])
expected = {
    ('sales', 'orders', 'id'): (1, False),
    ('sales', 'orders', 'note'): (2, True),
    ('audit', 'orders', 'id'): (1, None),
    ('audit', 'orders', 'note'): (2, False),
}
for frame in (columns, columns.iloc[::-1]):
    old = frame.copy(deep=True)
    result = normalize_columns(frame)
    pd.testing.assert_frame_equal(old, frame)
    assert str(result.is_nullable.dtype) == 'boolean'
    assert len(result) == len(expected)
    actual = {(r.table_schema, r.table_name, r.column_name):
              (int(r.ordinal_position), None if pd.isna(r.is_nullable) else bool(r.is_nullable))
              for r in result.itertuples()}
    assert actual == expected
tables = columns[['table_schema', 'table_name']].drop_duplicates().copy()
tables['id'] = [10, 11]
tables['database'] = 'example'
tables['owner'] = 'synthetic'
out = normalize_tables(tables)
assert 'owner' not in out
assert list(zip(out.database, out.table_schema, out.table_name, out.id)) == [
    ('example', 'sales', 'orders', 10), ('example', 'audit', 'orders', 11)]
for invalid in ('maybe', '2', 'NULL'):
    try:
        normalize_columns(columns.assign(is_nullable=invalid))
    except ValueError as exc:
        assert 'is_nullable' in str(exc)
    else:
        raise AssertionError('unknown nullability silently accepted')
print('EVIDENCE AUTO_ONTOLOGY tables=2 columns=4 orders=2 unknown_rejected=3')
