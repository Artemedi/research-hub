#!/usr/bin/env bash
# Two disposable postmasters sharing only a private Unix socket directory.
set -euo pipefail
export PGHOST=/tmp PGUSER=postgres PGPORT=55432
unset PGDATABASE
cd /tmp
[[ $EUID -ne 0 && ! -e primary && ! -e standby ]]
initdb -D primary --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject >/dev/null
boot() {
    pg_ctl -D "$1" -l "$1.log" -o "-c listen_addresses='' -k /tmp -p $2 -c shared_buffers=24MB -c autovacuum=off" -w start
}
sql() { psql -X -v ON_ERROR_STOP=1 -Atq -p "$1" -d postgres -c "$2"; }
await_state() {
    for attempt in {1..120}; do
        [[ $(sql 55433 "$1") == t ]] && return
        sleep 0.05
    done
    echo 'standby did not reach expected state' >&2
    exit 1
}
boot primary 55432
trap 'pg_ctl -D standby -m immediate -w stop; pg_ctl -D primary -m immediate -w stop' EXIT
[[ $(sql 55432 'SHOW server_version_num') == "$1" ]]
sql 55432 "CREATE ROLE observer LOGIN; ALTER ROLE observer SET default_transaction_read_only=on;
 CREATE TABLE sample(n int); INSERT INTO sample VALUES (0); GRANT SELECT ON sample TO observer"
pg_basebackup -h /tmp -p 55432 -D standby -R -c fast -X stream
boot standby 55433
await_state 'SELECT pg_is_in_recovery() AND n=0 FROM sample'
capture() {
    PGUSER=observer sql "$1" "SELECT json_build_object('kind','$2','replica',pg_is_in_recovery(),
      'version',current_setting('server_version_num'),'observed',clock_timestamp(),
      'lsn',CASE WHEN pg_is_in_recovery() THEN pg_last_wal_replay_lsn()
                 ELSE pg_current_wal_insert_lsn() END,'value',n)
      FROM sample WHERE current_setting('transaction_read_only')='on'"
}
for cycle in {1..6}; do
    capture 55432 history > history.json
    sql 55433 'SELECT pg_wal_replay_pause()' >/dev/null
    await_state "SELECT pg_get_wal_replay_pause_state()='paused'"
    sql 55432 'UPDATE sample SET n=n+1'
    fence=$(sql 55432 'SELECT pg_current_wal_flush_lsn()')
    await_state "SELECT pg_last_wal_receive_lsn()>='$fence' AND pg_last_wal_replay_lsn()<'$fence'"
    capture 55432 live > live.json &
    pid=$!
    capture 55433 live > stale.json
    wait "$pid"
    sql 55433 'SELECT pg_wal_replay_resume()' >/dev/null
    await_state "SELECT pg_last_wal_replay_lsn()>='$fence' AND n=$cycle FROM sample"
    psql -X -v ON_ERROR_STOP=1 -Atq -d postgres -v fence="$fence" -v cycle="$cycle" -v version="$1" <<'SQL'
CREATE TEMP TABLE observed AS
 SELECT name, pg_read_file('/tmp/'||name||'.json')::jsonb AS doc
 FROM unnest(ARRAY['history','live','stale']) name;
CREATE TEMP VIEW scoped AS
 SELECT doc FROM observed WHERE doc ?& ARRAY['kind','replica','version','observed','lsn','value']
 AND doc->>'kind'='live' AND (doc->>'replica')::boolean IS FALSE;
SELECT 1 / (count(*)=3 AND bool_and(
 (doc->>'value')::int=CASE WHEN name='live' THEN :cycle ELSE :cycle-1 END AND
 (doc->>'replica')::boolean=(name='stale') AND
 (doc->>'kind'='history')=(name='history') AND
 (doc->>'version')=:'version' AND (doc->>'observed')::timestamptz<=clock_timestamp() AND
 ((doc->>'lsn')::pg_lsn>=:'fence'::pg_lsn)=(name='live') AND
 doc=doc::text::jsonb))::int FROM observed;
SELECT 1 / ((jsonb_object_agg('sample', doc->'value' ORDER BY CASE name WHEN 'history' THEN 1 WHEN 'live' THEN 2 ELSE 3 END)->>'sample')::int=:cycle-1)::int FROM observed;
SELECT 1 / (count(*)=1 AND max((doc->>'value')::int)=:cycle)::int FROM scoped;
CREATE TEMP TABLE original AS TABLE observed;
DELETE FROM observed;
INSERT INTO observed SELECT name,doc-k FROM original CROSS JOIN LATERAL jsonb_object_keys(doc) k;
SELECT 1 / ((SELECT count(*) FROM observed)=18 AND NOT EXISTS (SELECT FROM scoped))::int;
SELECT 'EVIDENCE REPLICA',:cycle, sum(length(doc::text)),length(max(doc->>'value')) FROM original;
SQL
done
