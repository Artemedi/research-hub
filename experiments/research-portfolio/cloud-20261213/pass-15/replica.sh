#!/usr/bin/env bash
# Two disposable postmasters sharing only a private Unix socket directory.
set -euo pipefail
export PGHOST=/tmp PGUSER=postgres PGPORT=55432
unset PGDATABASE
cd /tmp
[[ $EUID -ne 0 && ! -e primary && ! -e standby ]]
initdb -D primary --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject >/dev/null
# Only observer may use the private loopback. Replication stays on Unix sockets.
sed -i '1i host postgres observer 127.0.0.1/32 scram-sha-256' primary/pg_hba.conf
boot() {
    echo "work_mem=$((4096*(1+$2-55432)))" >> "$1/postgresql.conf"
    pg_ctl -D "$1" -l "$1.log" -o "-c listen_addresses=127.0.0.1 -k /tmp -p $2 -c shared_buffers=24MB -c autovacuum=off" -w start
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
sql 55432 "CREATE ROLE observer LOGIN PASSWORD 'lab-only-no-secret'; ALTER ROLE observer SET default_transaction_read_only=on;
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

# Use only the container loopback for Toolbox. The fixture contains one SELECT.
export HOME=/tmp
rpc() {
    printf '%s\n' "$2" >&"${server[1]}"
    local line
    while IFS= read -r -t 25 line <&"${server[0]}"; do
        printf '%s\n' "$line" > response.json
        if [[ $(sql 55432 "SELECT pg_read_file('/tmp/response.json')::jsonb->>'id'") == "$1" ]]; then
            return
        fi
    done
    echo "Missing response $1" >&2
    return 1
}
read_toolbox() {
    local port=$2 phase=$3
    sed -e "s/5432/$port/" -e 's/database: lab/database: postgres/' /tools.yaml > config.yaml
    expected=4096
    if [[ $port == 55433 ]]; then expected=8192; fi
    if [[ $phase == live ]]; then expected=$((12288-expected)); fi
    direct=$(PGUSER=observer sql "$port" "SELECT setting,unit,pg_is_in_recovery(),current_setting('server_version_num')
                                         FROM pg_settings WHERE name='work_mem'")
    role=f
    if [[ $port == 55433 ]]; then role=t; fi
    [[ $direct == "$expected|kB|$role|$1" ]]
    coproc server { exec /usr/local/bin/toolbox --config /tmp/config.yaml --stdio; }
    listener=$server_PID
    rpc 1 '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"offline-check","version":"1"}}}'
    printf '%s\n' '{"jsonrpc":"2.0","method":"notifications/initialized"}' >&"${server[1]}"
    rpc 2 '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
    [[ $(sql 55432 "SELECT jsonb_array_length(t),t->0->>'name' FROM
       (SELECT pg_read_file('/tmp/response.json')::jsonb#>'{result,tools}' t) s") == '1|get_live_pg_setting' ]]
    start=$(date +%s%N)
    rpc 3 '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_live_pg_setting","arguments":{"setting":"work_mem"}}}'
    end=$(date +%s%N)
    psql -X -v ON_ERROR_STOP=1 -Atq -d postgres -v phase="$phase" -v expected="$expected" -v version="$1" -v role="$role" -v start="$start" -v finish="$end" <<'SQL'
CREATE TEMP VIEW result AS SELECT (pg_read_file('/tmp/response.json')::jsonb#>>'{result,content,0,text}')::jsonb AS doc;
SELECT 'EVIDENCE TOOLBOX',jsonb_typeof(doc),jsonb_path_query_array(doc,'strict $.** ? (@.type() == "object").keyvalue().key') FROM result;
SELECT 1 / coalesce((jsonb_path_query_first(doc,'$.**.setting')#>>'{}'=:'expected'
 AND jsonb_path_query_first(doc,'$.**.unit')#>>'{}'='kB'
 AND jsonb_path_query_first(doc,'$.**.name')#>>'{}'='work_mem')::int,0) FROM result;
CREATE TEMP TABLE saved AS SELECT jsonb_build_object('kind','live','replica',:'role'::boolean,
 'version',:'version','start_ns',:start,'finish_ns',:finish,'response',doc) AS data FROM result;
SELECT 'EVIDENCE TOOLBOX bound',data->>'version',data->>'replica',:finish-:start,
 1 / ((data->>'finish_ns')::bigint>=(data->>'start_ns')::bigint AND data->>'kind'='live'
 AND data->>'version'=:'version' AND (data->>'replica')::boolean=:'role'::boolean)::int FROM saved;
SELECT 'OBSERVED ' || (data || jsonb_build_object('phase',:'phase'))::text FROM saved;
SQL
    rpc 4 '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"not_registered","arguments":{}}}'
    [[ $(sql 55432 "SELECT d ? 'error' OR coalesce((d#>>'{result,isError}')::boolean,false)
       FROM (SELECT pg_read_file('/tmp/response.json')::jsonb d) s") == t ]]
    kill "$listener"
    wait "$listener" || true
    unset server
}

for port in 55432 55433; do read_toolbox "$1" "$port" history; done
echo 'work_mem=8192' >> primary/postgresql.conf
echo 'work_mem=4096' >> standby/postgresql.conf
for node in primary standby; do pg_ctl -D "$node" reload; done
for attempt in {1..100}; do
    if [[ $(sql 55432 'SHOW work_mem') == 8MB && $(sql 55433 'SHOW work_mem') == 4MB ]]; then break; fi
    sleep 0.05
done
for port in 55432 55433; do read_toolbox "$1" "$port" live; done
