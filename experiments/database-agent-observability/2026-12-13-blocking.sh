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
sql postgres 'CREATE TABLE queue(id int PRIMARY KEY, value int);
              INSERT INTO queue VALUES (1,0),(2,0)'
# The harness knows the holder PID before observing the wait graph.
for run in 1 2 3; do
  dir=/tmp/case$run
  mkdir "$dir"
  cd "$dir"
  psql -X -v ON_ERROR_STOP=1 -Atq -d postgres <<'SQL' &
BEGIN;
SELECT pg_backend_pid() \g holder
UPDATE queue SET value=value+1 WHERE id=1;
\! touch ready
\! while [ ! -e release ]; do sleep 0.05; done
COMMIT;
SQL
  holder_job=$!
  for i in {1..100}; do
    if [[ -f ready ]]; then break; fi
    sleep 0.05
  done
  [[ -f ready ]]
  holder=$(cat holder)
  [[ $holder =~ ^[0-9]+$ ]]
  # Unrelated work must finish while the first row is still locked.
  [[ $(sql postgres "SET lock_timeout='2s'; UPDATE queue SET value=value+1 WHERE id=2 RETURNING value") = "$run" ]]
  PGAPPNAME=synthetic_waiter psql -X -v ON_ERROR_STOP=1 -Atq -d postgres \
    -c "SET lock_timeout='20s'; UPDATE queue SET value=value+1 WHERE id=1 RETURNING value" > result &
  waiter_job=$!
  observe() {
    sql postgres "SELECT pid,unnest(pg_blocking_pids(pid)) FROM pg_stat_activity
      WHERE datname=current_database() AND application_name='synthetic_waiter' AND wait_event_type='Lock'"
  }
  for i in {1..100}; do
    edge=$(observe)
    if [[ -n $edge ]]; then break; fi
    sleep 0.05
  done
  [[ $edge =~ ^[0-9]+\|[0-9]+$ ]]
  [[ ${edge#*|} = "$holder" ]]
  echo "$edge" > history
  touch release
  wait "$holder_job"
  wait "$waiter_job"
  [[ $(cat result) = "$((2*run))" ]]
  [[ -z $(observe) && $(cat history) = "$edge" ]]
  [[ $(sql postgres "SELECT count(*) FROM pg_stat_activity WHERE pid IN ($holder,${edge%|*})") = 0 ]]
  echo "EVIDENCE BLOCKING trial=$run live_match=1 post_edges=0 saved_match=1 independent_update=1"
done
