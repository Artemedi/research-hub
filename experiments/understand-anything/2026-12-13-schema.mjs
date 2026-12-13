import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { SQLParser } from './sql-parser.ts';

const fixtures = [
  ['basic', 'CREATE TABLE orders (id INT, amount REAL);', [], []],
  ['conditional', 'CREATE TABLE IF NOT EXISTS items (id INT, qty INT);', [], []],
  ['view', 'CREATE TABLE t (id INT); CREATE VIEW visible AS SELECT id FROM t;', [], []],
  ['index', 'CREATE TABLE t (id INT); CREATE UNIQUE INDEX ix ON t(id);', [], []],
  ['names', 'CREATE TABLE t (id INT, keyword TEXT, checksum TEXT);',
    ['column:t.checksum', 'column:t.keyword'], []],
  ['comment', '-- CREATE TABLE ghost (code INT);\nCREATE TABLE t (id INT);',
    [], ['column:ghost.code', 'table:ghost']],
  ['literal', "CREATE TABLE t (id INT); SELECT 'CREATE VIEW ghost AS SELECT 1';",
    [], ['view:ghost']],
];
for (const [id, sql, missing, extra] of fixtures) {
  const db = new DatabaseSync(':memory:');
  db.exec(sql);
  const actual = new SQLParser().analyzeFile('fixture.sql', sql).definitions.flatMap(d => [
    d.kind + ':' + d.name, ...d.fields.map(f => 'column:' + d.name + '.' + f),
  ]);
  const expected = [];
  for (const { type, name } of db.prepare('SELECT type, name FROM sqlite_schema').all()) {
    expected.push(type + ':' + name);
    if (type === 'table') {
      for (const row of db.prepare('SELECT name FROM pragma_table_info(?)').all(name)) {
        expected.push('column:' + name + '.' + row.name);
      }
    }
  }
  db.close();
  assert.equal(actual.length, new Set(actual).size);
  assert.deepEqual(expected.filter(x => !actual.includes(x)).sort(), missing, id);
  assert.deepEqual(actual.filter(x => !expected.includes(x)).sort(), extra, id);
}
console.log('EVIDENCE SQLParser SQLite controls=4 counterexamples=3 missing_columns=2 extra_objects=2');
