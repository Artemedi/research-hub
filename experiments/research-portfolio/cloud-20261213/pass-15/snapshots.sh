#!/usr/bin/env bash
# The container supplies a new tmpfs and an unprivileged user. No TCP.
set -euo pipefail
export PGHOST=/tmp PGPORT=55432 PGUSER=postgres PGDATA=/tmp/pgdata
unset PGDATABASE
[[ $EUID -ne 0 && ! -e "$PGDATA" ]]
initdb --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject -U postgres >/dev/null
pg_ctl -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -p 55432 -c shared_buffers=32MB -c autovacuum=off" -w start
trap 'pg_ctl -m fast -w stop' EXIT
psql -X -v ON_ERROR_STOP=1 -Atq -d postgres <<'SQL'
CREATE TABLE facts(n int);
CREATE FUNCTION reads(q text) RETURNS int LANGUAGE plpgsql AS $$
DECLARE report jsonb;
BEGIN
    EXECUTE 'EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON, TIMING OFF) '||q INTO report;
    RETURN (report#>>'{0,Plan,Shared Hit Blocks}')::int + (report#>>'{0,Plan,Shared Read Blocks}')::int;
END $$;
SQL
for n in 10 100 1000; do
    for action in rollback insert replace delete; do
        count=$n
        total=$((n*(n+1)/2))
        finish=COMMIT
        case "$action" in
            rollback) change='UPDATE facts SET n=0'; finish=ROLLBACK ;;
            insert) change="INSERT INTO facts VALUES ($((n+1)))"; count=$((n+1)); total=$((total+n+1)) ;;
            replace) change='UPDATE facts SET n=401 WHERE n=1'; total=$((total+400)) ;;
            delete) change="DELETE FROM facts WHERE n=$n"; count=$((n-1)); total=$((total-n)) ;;
        esac
        psql -X -v ON_ERROR_STOP=1 -Atq -d postgres <<SQL
TRUNCATE facts;
INSERT INTO facts SELECT generate_series(1,$n);
ANALYZE facts;
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT count(*) AS qty,sum(n) AS amount,'facts'::regclass::oid AS oid FROM facts \gset old_
SELECT 1 / (:old_qty=$n AND :old_amount=$((n*(n+1)/2)))::int;
\! psql -X -v ON_ERROR_STOP=1 -Atq -d postgres -c 'BEGIN; $change; SELECT 1 / (sum(n)=$([[ $action == rollback ]] && echo 0 || echo "$total"))::int FROM facts; $finish' && touch /tmp/writer-ok
SELECT 1 / ((pg_stat_file('/tmp/writer-ok')).size=0 AND count(*)=:old_qty AND sum(n)=:old_amount)::int FROM facts;
COMMIT;
SELECT count(*) AS qty FROM facts \gset probe_
SELECT count(*) AS qty,sum(n) AS amount,'facts'::regclass::oid AS oid FROM facts \gset new_
SELECT 1 / (:old_oid=:new_oid AND :new_qty=$count AND :new_amount=$total)::int;
SELECT 'EVIDENCE FIXED',$n,'$action',
       (:old_qty=$count AND :old_amount=$total)::int,
       ((:probe_qty<>:old_qty AND :new_amount=$total) OR
        (:probe_qty=:old_qty AND :old_amount=$total))::int,
       (:new_qty=$count AND :new_amount=$total)::int,
       reads('SELECT count(*) FROM facts'),reads('SELECT count(*),sum(n) FROM facts');
SQL
        rm /tmp/writer-ok
    done
done
