#!/usr/bin/env bash
# stdout is a private pipe to the offline schema verifier.
set -euo pipefail
export PGHOST=/tmp PGPORT=55432 PGUSER=postgres PGDATA=/tmp/pgdata HOME=/tmp
unset PGDATABASE
[[ $EUID -ne 0 && ! -e "$PGDATA" ]]
initdb --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject -U postgres >/dev/null
pg_ctl -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -p 55432 -c shared_buffers=32MB -c autovacuum=off" -w start >/dev/null
trap 'touch /tmp/release; pg_ctl -m immediate -w stop >/dev/null' EXIT
sql() { psql -X -v ON_ERROR_STOP=1 -Atq -d postgres "$@"; }
[[ $(sql -c 'SHOW server_version_num') == "$1" ]]
sql <<'SQL'
CREATE ROLE pgbot_ro LOGIN;
CREATE ROLE limited LOGIN;
GRANT CONNECT ON DATABASE postgres TO pgbot_ro,limited;
GRANT pg_monitor TO pgbot_ro;
ALTER ROLE pgbot_ro SET default_transaction_read_only=on;
ALTER ROLE limited SET default_transaction_read_only=on;
ALTER ROLE pgbot_ro SET statement_timeout=15000;
ALTER ROLE limited SET statement_timeout=15000;
CREATE TABLE a AS SELECT 1 AS i;
CREATE TABLE b AS SELECT 2 AS i;
SELECT pg_stat_force_next_flush() \g /dev/null
SQL
snapshot() {
    sql -c "SELECT sum(n_tup_ins),sum(n_tup_upd),sum(n_tup_del),
      (SELECT array_agg(i ORDER BY i) FROM a),(SELECT array_agg(i ORDER BY i) FROM b)
      FROM pg_stat_user_tables"
}
oracle="SELECT count(distinct pid),count(*) FROM pg_stat_activity
 CROSS JOIN LATERAL unnest(pg_blocking_pids(pid)) b WHERE application_name LIKE 'trial_wait%'"
until_equal() {
    for attempt in {1..100}; do
        [[ $(sql -c "$1") == "$2" ]] && return 0
        sleep 0.05
    done
    echo "oracle did not stabilize" >&2
    return 1
}
sample() {
    local expected="$2|$(($1*$2))" start end
    [[ $(sql -c "$oracle") == "$expected" ]]
    start=$(date +%s%N)
    pgbot inspect "host=/tmp port=55432 dbname=postgres user=$3" --json --no-store \
      --interval 500ms --window 1s --ash-hz 0 --fail-on none >/tmp/report
    end=$(date +%s%N)
    [[ $(sql -c "$oracle") == "$expected" ]]
    printf '%s %s %s %s ' "$1" "$2" "$3" "$(((end-start)/1000))"
    base64 -w0 /tmp/report
    echo
}
before=$(snapshot)
for trial in {1..6}; do
    for topology in 11 21 31 12 22; do
        h=${topology:0:1}
        w=${topology:1:1}
        rm -f /tmp/release
        for ((i=0;i<h;i++)); do
            sql >/dev/null <<'SQL' &
BEGIN;
LOCK TABLE a,b IN ACCESS SHARE MODE;
\! while [ ! -f /tmp/release ]; do sleep 0.05; done
ROLLBACK;
SQL
        done
        until_equal "SELECT count(*) FROM pg_locks WHERE relation IN ('a'::regclass,'b'::regclass)
            AND mode='AccessShareLock' AND granted" "$((2*h))"
        for t in a b; do
            PGAPPNAME=trial_wait_$t sql -c "BEGIN; LOCK TABLE $t IN ACCESS EXCLUSIVE MODE; ROLLBACK" >/dev/null &
            if [[ $w == 1 ]]; then break; fi
        done
        until_equal "$oracle" "$w|$((h*w))"
        sample "$h" "$w" pgbot_ro
        touch /tmp/release
        wait
    done
    sample 0 0 pgbot_ro
done
sample 0 0 limited
[[ $(snapshot) == "$before" ]]
echo "EVIDENCE DML $1 $before unchanged" >&2
