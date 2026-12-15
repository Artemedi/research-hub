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
CREATE SCHEMA active_data;
CREATE SCHEMA older_data;
CREATE TEMP TABLE timings(q int, arm int, micros numeric, wrong int, refused int);
DO $$
DECLARE
    n int; arm int; round_no int; t text; k text; attrs text;
    wanted oid; other oid; stale oid; resolved oid; offered oid; chosen oid; source_name text;
    got_count int; got_type text; correct_count int; correct_type text;
    started timestamptz; reject int; bad int;
BEGIN
    ASSERT current_setting('server_version_num') = '180007';
    FOR n IN 1..12 LOOP
        t := 'object_' || n;
        k := CASE n%3 WHEN 0 THEN 'bigint' WHEN 1 THEN 'integer' ELSE 'smallint' END;
        SELECT string_agg(', x'||i||' text','' ORDER BY i) INTO attrs FROM generate_series(1,n) i;
        EXECUTE format('CREATE TABLE older_data.%I(id text PRIMARY KEY)',t);
        other := to_regclass('older_data.'||t);
        EXECUTE format('CREATE TABLE active_data.%I(id text PRIMARY KEY)',t);
        stale := to_regclass('active_data.'||t);
        EXECUTE format('DROP TABLE active_data.%I',t);
        EXECUTE format('CREATE TABLE active_data.%I(id %s PRIMARY KEY %s)',t,k,attrs);
        wanted := to_regclass('active_data.'||t);
        SELECT count(*), max(data_type) FILTER (WHERE column_name='id')
          INTO correct_count,correct_type FROM information_schema.columns
          WHERE table_schema='active_data' AND table_name=t;
        ASSERT correct_count=n+1 AND correct_type=k AND wanted<>stale;
        offered := CASE n%4 WHEN 1 THEN other WHEN 3 THEN stale ELSE wanted END;
        source_name := CASE WHEN n%4<>2 THEN 'active_data.'||t END;
        FOR round_no IN 0..40 LOOP
            FOR offset_no IN 0..2 LOOP
                arm := (n+offset_no+round_no)%3;
                reject := 0;
                started := clock_timestamp();
                chosen := offered;
                IF arm=1 AND (source_name IS DISTINCT FROM 'active_data.'||t
                    OR offered IS DISTINCT FROM to_regclass('active_data.'||t)::oid) THEN
                    chosen := to_regclass('active_data.'||t);
                    reject := 1;
                ELSIF arm=2 THEN
                    resolved := to_regclass('active_data.'||t);
                    IF source_name IS DISTINCT FROM 'active_data.'||t OR offered IS DISTINCT FROM resolved THEN
                        chosen := resolved;
                        reject := 1;
                    END IF;
                END IF;
                SELECT count(*),max(format_type(atttypid,atttypmod)) FILTER (WHERE attname='id')
                  INTO got_count,got_type FROM pg_attribute
                  WHERE attrelid=chosen AND attnum>0 AND NOT attisdropped;
                bad := (got_count<>correct_count)::int + (got_type IS DISTINCT FROM correct_type)::int;
                IF round_no>0 THEN
                    INSERT INTO timings VALUES(n,arm,extract(epoch FROM clock_timestamp()-started)*1000000,bad,reject);
                END IF;
            END LOOP;
        END LOOP;
    END LOOP;
    ASSERT (SELECT count(*) FROM timings)=1440;
    ASSERT (SELECT sum(wrong) FROM timings WHERE timings.arm=0)=480;
    ASSERT (SELECT sum(wrong) FROM timings WHERE timings.arm=1)=0;
    ASSERT (SELECT sum(refused) FROM timings WHERE timings.arm=1)=360;
    ASSERT (SELECT sum(wrong) FROM timings WHERE timings.arm=2)=0;
    ASSERT (SELECT sum(refused) FROM timings WHERE timings.arm=2)=360;
END $$;
SELECT 'EVIDENCE CASCADE',arm,count(*),sum((wrong=0)::int),sum(wrong),sum(refused),
       percentile_disc(0.95) WITHIN GROUP (ORDER BY micros)
FROM timings GROUP BY arm ORDER BY arm;
SQL
