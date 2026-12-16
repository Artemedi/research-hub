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
CREATE SCHEMA east;
CREATE SCHEMA west;
CREATE TEMP TABLE results(direction int, question int, phase int, actual int, estimate int,
                          bytes int, a_ok boolean, b_ok boolean, c_ok boolean);
DO $$
DECLARE
    direction_id int;
    q int;
    stage int;
    namespace text;
    query_text text;
    expected int;
    binding oid;
    current_id oid;
    original jsonb;
    previous jsonb;
    fresh jsonb;
    by_path jsonb;
    by_oid jsonb;
    previous_path text;
    expected_pair jsonb;
BEGIN
    ASSERT current_setting('server_version_num')='180007';
    FOR direction_id IN 0..1 LOOP
        FOR q IN 1..12 LOOP
            query_text := format('SELECT * FROM sample_%s',q);
            FOREACH namespace IN ARRAY ARRAY['east','west'] LOOP
                PERFORM set_config('search_path',namespace,true);
                EXECUTE format('CREATE TABLE sample_%s AS SELECT generate_series(1,%s) AS n',q,q*10);
                EXECUTE format('ANALYZE sample_%s',q);
                IF namespace='west' THEN
                    EXECUTE format('INSERT INTO sample_%s SELECT generate_series(1,%s)',q,q*3);
                END IF;
            END LOOP;
            FOR stage IN 0..3 LOOP
                namespace := CASE WHEN (stage<2)=(direction_id=0) THEN 'east' ELSE 'west' END;
                PERFORM set_config('search_path',namespace,true);
                IF stage=3 THEN
                    EXECUTE format('DROP TABLE sample_%s',q);
                    EXECUTE format('CREATE TABLE sample_%s AS SELECT generate_series(1,%s) AS n',q,q*17);
                END IF;
                expected := q * CASE WHEN stage=3 THEN 17 WHEN namespace='west' THEN 13 ELSE 10 END;
                current_id := to_regclass('sample_'||q)::oid;
                EXECUTE 'EXPLAIN (ANALYZE, VERBOSE, FORMAT JSON, TIMING OFF) '||query_text INTO fresh;
                fresh := fresh->0->'Plan';
                expected_pair := jsonb_build_object('Schema',namespace,'Actual Rows',expected);
                ASSERT (fresh @> expected_pair) IS TRUE;
                IF stage=0 THEN
                    original := fresh;
                ELSE
                    by_path := CASE WHEN namespace=previous_path THEN previous ELSE fresh END;
                    by_oid := CASE WHEN namespace=previous_path AND binding=current_id THEN previous ELSE fresh END;
                    INSERT INTO results VALUES(direction_id,q,stage,expected,(fresh->>'Plan Rows')::int,
                        octet_length(fresh::text),original @> expected_pair,by_path @> expected_pair,by_oid @> expected_pair);
                END IF;
                previous_path := namespace;
                binding := current_id;
                previous := fresh;
            END LOOP;
            EXECUTE format('DROP TABLE east.sample_%s,west.sample_%s',q,q);
        END LOOP;
    END LOOP;
    ASSERT (SELECT count(*)=72 AND bool_and(a_ok=(phase=1) AND b_ok=(phase<>3) AND c_ok)
            FROM results);
END $$;
SELECT 'EVIDENCE PLAN',direction,phase,count(*),sum(a_ok::int),sum(b_ok::int),sum(c_ok::int),
       min(bytes),max(bytes) FROM results GROUP BY direction,phase ORDER BY direction,phase;
SELECT 'EVIDENCE SERIES',direction,json_agg(ARRAY[estimate,actual] ORDER BY question)
FROM results WHERE phase=2 GROUP BY direction ORDER BY direction;
SQL
