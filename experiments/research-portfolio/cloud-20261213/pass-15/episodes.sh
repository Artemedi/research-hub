#!/usr/bin/env bash
# Disposable tmpfs cluster in a networkless, non-root container only.
set -euo pipefail
export PGHOST=/tmp PGPORT=55432 PGUSER=postgres PGDATA=/tmp/pgdata
unset PGDATABASE
[[ $EUID -ne 0 && ! -e "$PGDATA" ]]
initdb --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject -U postgres >/dev/null
pg_ctl -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -p 55432 -c shared_buffers=32MB -c autovacuum=off" -w start
trap 'pg_ctl -m fast -w stop' EXIT
sql() { psql -X -v ON_ERROR_STOP=1 -Atq -d "$1" -c "$2"; }
[[ $(sql postgres 'SHOW server_version_num') = 180007 ]]
sql postgres 'CREATE DATABASE seed'
sql seed "CREATE TABLE events(id int, kind text); INSERT INTO events VALUES(1,'CPU')"
judge="SELECT kind FROM events WHERE id=1 ORDER BY kind='WAIT' DESC LIMIT 1"
for action in ROLLBACK COMMIT; do
  for trial in 1 2 3 4; do
    order=(reuse clone)
    if (( trial % 2 == 0 )); then order=(clone reuse); fi
    for arm in "${order[@]}"; do
      sql postgres 'CREATE DATABASE episode TEMPLATE seed STRATEGY WAL_LOG'
      [[ $(sql episode "BEGIN; INSERT INTO events VALUES(1,'WAIT'); $judge; $action") = WAIT ]]
      lsn=$(sql postgres 'SELECT pg_current_wal_insert_lsn()')
      start=$(date +%s%N)
      db=episode
      if [[ $arm = clone ]]; then
        sql postgres 'CREATE DATABASE fresh TEMPLATE seed STRATEGY WAL_LOG'
        db=fresh
      fi
      answer=$(sql "$db" "ROLLBACK; $judge" 2>/tmp/warning)
      elapsed=$(( $(date +%s%N) - start ))
      wal=$(sql postgres "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(),'$lsn')")
      expected=CPU
      if [[ $arm = reuse && $action = COMMIT ]]; then expected=WAIT; fi
      [[ "$answer" = "$expected" ]]
      echo "EVIDENCE EPISODE $trial $action $arm $answer $elapsed $wal"
      if [[ $arm = clone ]]; then sql postgres 'DROP DATABASE fresh'; fi
      sql postgres 'DROP DATABASE episode'
      [[ $(sql seed "SELECT count(*), min(kind), max(id) FROM events") = '1|CPU|1' ]]
    done
  done
done
