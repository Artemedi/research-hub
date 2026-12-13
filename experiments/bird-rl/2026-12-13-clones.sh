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
sql postgres 'CREATE DATABASE seed'
sql seed "CREATE TABLE tasks(id int PRIMARY KEY, status text NOT NULL);
  INSERT INTO tasks SELECT i, 'ready' FROM generate_series(1,20000) i;
  CREATE SEQUENCE task_token START WITH 1"
state() {
  sql "$1" "SELECT (SELECT count(*) FROM tasks),
    (SELECT count(*) FROM tasks WHERE status <> CASE WHEN id <= $2 THEN 'done' ELSE 'ready' END),
    (SELECT count(*) FROM tasks WHERE id NOT BETWEEN 1 AND 20000),
    last_value, is_called, to_regclass('public.marker') IS NOT NULL FROM task_token"
}
clean='20000|0|0|1|f|f'
[[ $(state seed 0) = "$clean" ]]
clone_db() {
  sql postgres "CREATE DATABASE $1 TEMPLATE seed STRATEGY WAL_LOG"
  [[ $(state "$1" 0) = "$clean" ]]
}
mutate() {
  local db=$1 n=$2
  [[ $(sql "$db" "BEGIN; SELECT nextval('task_token'); UPDATE tasks SET status='done' WHERE id <= $n;
    CREATE TABLE marker(id int); INSERT INTO marker VALUES ($n); COMMIT") = 1 ]]
  [[ $(state "$db" "$n") = '20000|0|0|1|t|t' ]]
  [[ $(sql "$db" 'SELECT id FROM marker') = "$n" ]]
}
clone_db control
[[ $(sql control "BEGIN; SELECT nextval('task_token'); UPDATE tasks SET status='done';
  CREATE TABLE marker(id int); ROLLBACK") = 1 ]]
[[ $(state control 0) = '20000|0|0|1|t|f' ]]
[[ $(sql control "SELECT nextval('task_token')") = 2 ]]
start=$(sql postgres 'SELECT pg_current_wal_insert_lsn()')
for db in traj1 traj2 traj3; do
  before=$(date +%s%N)
  clone_db "$db"
  echo "CLONE $db setup_and_check_ns=$(( $(date +%s%N) - before ))"
  if [[ $db = traj1 ]]; then mutate traj1 10; fi
done
# Both transactions must be live before either commits.
for pair in traj2:20 traj3:30; do
  db=${pair%:*}
  n=${pair#*:}
  (
    psql -X -v ON_ERROR_STOP=1 -Atq -d "$db" > "/tmp/$db.result" <<SQL
BEGIN;
SELECT nextval('task_token');
UPDATE tasks SET status='done' WHERE id <= $n;
CREATE TABLE marker(id int);
INSERT INTO marker VALUES ($n);
\! touch /tmp/$db.ready
\! while [ ! -e /tmp/go ]; do sleep 0.05; done
COMMIT;
SQL
  ) &
  if [[ $db = traj2 ]]; then left=$!; else right=$!; fi
done
for i in {1..200}; do
  if [[ -f /tmp/traj2.ready && -f /tmp/traj3.ready ]]; then break; fi
  sleep 0.05
done
[[ -f /tmp/traj2.ready && -f /tmp/traj3.ready ]]
[[ $(sql postgres "SELECT count(*) FROM pg_stat_activity WHERE datname IN ('traj2','traj3') AND state='idle in transaction'") = 2 ]]
touch /tmp/go
wait "$left"
wait "$right"
for pair in traj2:20 traj3:30; do
  db=${pair%:*}
  n=${pair#*:}
  [[ $(cat "/tmp/$db.result") = 1 ]]
  [[ $(state "$db" "$n") = '20000|0|0|1|t|t' ]]
  [[ $(sql "$db" 'SELECT id FROM marker') = "$n" ]]
done
[[ $(state seed 0) = "$clean" && $(state traj1 10) = '20000|0|0|1|t|t' ]]
wal=$(sql postgres "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), '$start')")
echo "EVIDENCE BIRD postgres=$version clean_clones=3 concurrent=2 rollback_next=2 wal_bytes=$wal data_kib=$(du -sk "$PGDATA" | cut -f1) cgroup_bytes=$(cat /sys/fs/cgroup/memory.current)"
