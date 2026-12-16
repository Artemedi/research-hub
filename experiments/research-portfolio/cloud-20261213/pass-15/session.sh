#!/usr/bin/env bash
# The container supplies a new tmpfs and an unprivileged user. No TCP.
set -euo pipefail
export PGHOST=/tmp PGPORT=55432 PGUSER=postgres PGDATA=/tmp/pgdata
unset PGDATABASE
[[ $EUID -ne 0 && ! -e "$PGDATA" ]]
initdb --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject -U postgres >/dev/null
pg_ctl -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -p 55432 -c shared_buffers=32MB -c max_wal_size=96MB -c min_wal_size=32MB -c autovacuum=off" -w start
trap 'pg_ctl -m fast -w stop' EXIT
sql() { psql -X -v ON_ERROR_STOP=1 -Atq -d "$1" -c "$2"; }
[[ $(sql postgres 'SHOW server_version_num') == 180007 ]]
sql postgres 'CREATE DATABASE seed'
sql seed "CREATE TABLE events(kind text); INSERT INTO events VALUES ('CPU'); CREATE SEQUENCE ticket START WITH 1"
sql postgres 'ALTER DATABASE seed ALLOW_CONNECTIONS false'
for trial in 1 2 3; do
    for history in abort shadow commit number; do
        for offset in 0 1 2 3; do
            arm=$(((offset+trial)%4))
            sql postgres 'CREATE DATABASE episode TEMPLATE seed STRATEGY WAL_LOG'
            setup=''
            before=WAIT
            action="UPDATE events SET kind='WAIT';"
            reset=''
            expected=CPU
            ticket=1
            case "$history" in
                shadow)
                    setup="CREATE TEMP TABLE events AS SELECT 'WAIT'::text AS kind;"
                    action=''
                    if [[ $arm == 0 ]]; then expected=WAIT; fi ;;
                commit)
                    setup="UPDATE events SET kind='WAIT';"
                    action=''
                    if [[ $arm != 3 ]]; then expected=WAIT; fi ;;
                number)
                    action="SELECT 1 / (nextval('ticket')=1)::int;"
                    before=CPU
                    if [[ $arm != 3 ]]; then ticket=2; fi ;;
            esac
            case "$arm" in
                1) reset='DISCARD ALL;' ;;
                2) reset='\connect episode' ;;
                3) reset=$'CREATE DATABASE fresh TEMPLATE seed STRATEGY WAL_LOG;\n\\connect fresh' ;;
            esac
            psql -X -v ON_ERROR_STOP=1 -Atq -d episode <<SQL
$setup
BEGIN;
$action
SELECT 1 / ((SELECT kind FROM events)='$before')::int;
SELECT clock_timestamp() AS started, pg_current_wal_insert_lsn() AS lsn \gset
ROLLBACK;
$reset
SELECT (SELECT kind FROM events) AS diagnosis, nextval('ticket') AS n \gset
SELECT 'EVIDENCE SESSION',$trial,'$history',$arm,:'diagnosis',:n,
       round(extract(epoch FROM clock_timestamp()-:'started'::timestamptz)*1000000),
       pg_wal_lsn_diff(pg_current_wal_insert_lsn(),:'lsn');
SELECT 1 / (:'diagnosis'='$expected' AND :n=$ticket)::int;
SQL
            sql postgres 'DROP DATABASE episode'
            if [[ $arm == 3 ]]; then sql postgres 'DROP DATABASE fresh'; fi
        done
    done
done
sql postgres 'ALTER DATABASE seed ALLOW_CONNECTIONS true'
[[ $(sql seed "SELECT kind,last_value,is_called FROM events CROSS JOIN ticket") == 'CPU|1|f' ]]
