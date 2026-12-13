#!/usr/bin/env bash
# Synthetic only. A new local cluster in an isolated tmpfs, no TCP listener.
set -euo pipefail
export PGHOST=/tmp PGPORT=55432 PGUSER=postgres
unset PGDATABASE
export PGDATA=/tmp/pgdata
initdb --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject -U postgres >/dev/null
pg_ctl -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -p 55432 -c shared_buffers=32MB -c autovacuum=off" -w start
trap 'pg_ctl -m fast -w stop' EXIT
sql() { psql -X -v ON_ERROR_STOP=1 -Atq -d "$1" -c "$2"; }
version=$(sql postgres 'SHOW server_version_num')
[[ "$version" = 180007 ]]
export LC_ALL=C
for n in {0..5}; do
  sql postgres "CREATE SCHEMA s$n;
    CREATE TABLE s$n.base(id int PRIMARY KEY, part int, UNIQUE(id,part))"
done
for n in {0..5}; do
  m=$(((n+1)%6))
  sql postgres "CREATE TABLE s$n.simple(parent int REFERENCES s$n.base(id));
    CREATE TABLE s$n.pair(a int,b int,FOREIGN KEY(a,b) REFERENCES s$n.base(id,part));
    CREATE TABLE s$n.other(parent int REFERENCES s$m.base(id))"
  printf '%s\n' "s$n|simple|parent|s$n|base|id" "s$n|pair|a|s$n|base|id" \
    "s$n|pair|b|s$n|base|part" "s$n|other|parent|s$m|base|id" >> /tmp/expected
done
sort -o /tmp/expected /tmp/expected
sql postgres "SELECT ns.nspname,child.relname,ca.attname,ps.nspname,parent.relname,pa.attname
 FROM pg_constraint c
 JOIN pg_class child ON child.oid=c.conrelid
 JOIN pg_namespace ns ON ns.oid=child.relnamespace
 JOIN pg_class parent ON parent.oid=c.confrelid
 JOIN pg_namespace ps ON ps.oid=parent.relnamespace
 CROSS JOIN LATERAL unnest(c.conkey,c.confkey) AS k(src,dst)
 JOIN pg_attribute ca ON ca.attrelid=child.oid AND ca.attnum=k.src
 JOIN pg_attribute pa ON pa.attrelid=parent.oid AND pa.attnum=k.dst
 WHERE c.contype='f'" | sort > /tmp/paired
[[ $(cat /tmp/expected) = "$(cat /tmp/paired)" ]]
psql -X -v ON_ERROR_STOP=1 -Atq -d postgres -f /author.sql | sort > /tmp/observed
sort -u /tmp/observed > /tmp/unique
tp=$(comm -12 /tmp/expected /tmp/unique | wc -l)
fp=$(comm -13 /tmp/expected /tmp/unique | wc -l)
fn=$(comm -23 /tmp/expected /tmp/unique | wc -l)
echo "EVIDENCE FKS tables=24 expected=24 catalog=24 tp=$tp fp=$fp fn=$fn raw=$(wc -l < /tmp/observed)"
# This is a defect reproduction, never an acceptance of incorrect output.
[[ $tp = 18 && $fp = 18 && $fn = 6 ]]
[[ $(comm -13 /tmp/expected /tmp/unique | grep -Fc '|pair|') = 12 ]]
[[ $(comm -23 /tmp/expected /tmp/unique | grep -Fc '|other|') = 6 ]]
# Identical constraint names in adjacent schemas must not resolve to a local parent.
for n in {0..5}; do
  grep -Fxq "s$n|other|parent|s$n|base|id" /tmp/unique
  grep -Fxq "s$n|pair|a|s$n|base|part" /tmp/unique
  grep -Fxq "s$n|pair|b|s$n|base|id" /tmp/unique
  sql postgres "ALTER TABLE s$n.other RENAME CONSTRAINT other_parent_fkey TO unique_parent_$n"
done
# Rename only the constraints. The six cross-schema misses should remain.
psql -X -v ON_ERROR_STOP=1 -Atq -d postgres -f /author.sql | sort -u > /tmp/renamed
grep -Fv '|other|' /tmp/unique > /tmp/without_local_alias
[[ $(cat /tmp/renamed) = "$(cat /tmp/without_local_alias)" ]]
[[ $(comm -23 /tmp/expected /tmp/renamed | wc -l) = 6 ]]
echo "EVIDENCE FKS unique_names tp=18 fp=12 fn=6 removed_local_aliases=6"
