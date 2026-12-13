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
cat >/tmp/schema.sql <<'SQL'
CREATE SCHEMA a;
CREATE SCHEMA b;
CREATE TABLE a.items(id int PRIMARY KEY, label text NOT NULL);
CREATE TABLE b.items(id serial PRIMARY KEY, parent int REFERENCES a.items(id));
INSERT INTO a.items SELECT i, 'ряд-'||i FROM generate_series(1,20000) i;
INSERT INTO b.items(parent) SELECT generate_series(1,20000);
SQL
setup() {
  if [[ $1 = clone ]]; then
    sql postgres 'CREATE DATABASE trial TEMPLATE seed'
  else
    sql postgres "CREATE DATABASE $2"
    psql -X -v ON_ERROR_STOP=1 -Atq -d "$2" -f /tmp/schema.sql
  fi
}
check_clean() {
  [[ $(sql "$1" "SELECT count(*), count(*) FILTER (WHERE a.id=b.parent AND a.label='ряд-'||b.id),
      (SELECT count(*) FROM a.items),(SELECT count(*) FROM b.items),
      (SELECT last_value FROM b.items_id_seq),(SELECT is_called FROM b.items_id_seq),
      (SELECT count(*) FROM pg_constraint WHERE conrelid='b.items'::regclass
       AND confrelid='a.items'::regclass AND contype='f' AND convalidated),
      to_regclass('a.marker') IS NULL
      FROM a.items a JOIN b.items b USING(id)") = '20000|20000|20000|20000|20000|t|1|t' ]]
}
measure() {
  before=$(sql postgres 'SELECT pg_current_wal_insert_lsn()')
  start=$(date +%s%N)
  setup "$1" "$2"
  elapsed=$(( ($(date +%s%N) - start) / 1000 ))
  wal=$(sql postgres "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(),'$before')")
  check_clean "$2"
  echo "EVIDENCE SETUP arm=$1 us=$elapsed wal=$wal db_bytes=$(sql postgres "SELECT pg_database_size('$2')") cgroup_bytes=$(cat /sys/fs/cgroup/memory.current)"
}
measure seed seed
for arm in rebuild clone clone rebuild rebuild clone clone rebuild rebuild clone; do
  measure "$arm" trial
  [[ $(sql trial "UPDATE a.items SET label='dirty' WHERE id=1; CREATE TABLE a.marker(i int); SELECT nextval('b.items_id_seq')") = 20001 ]]
  [[ $(sql trial "SELECT label,to_regclass('a.marker') IS NOT NULL FROM a.items WHERE id=1") = 'dirty|t' ]]
  sql postgres 'DROP DATABASE trial'
  check_clean seed
done
echo "EVIDENCE SETUP clean=10 unchanged_seed=10 postgres=$version"
