#!/usr/bin/env bash
# Synthetic schemas only. Ephemeral tmpfs in an unprivileged offline container.
set -euo pipefail
export PGHOST=/tmp PGPORT=55432 PGUSER=postgres PGDATA=/tmp/pgdata LC_ALL=C
unset PGDATABASE
[[ $EUID -ne 0 && ! -e "$PGDATA" ]]
initdb --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject -U postgres >/dev/null
pg_ctl -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -p 55432 -c shared_buffers=32MB -c autovacuum=off" -w start
trap 'pg_ctl -m fast -w stop' EXIT
cd /tmp
sql() { psql -X -v ON_ERROR_STOP=1 -Atq -d postgres "$@"; }
[[ $(sql -c 'SHOW server_version_num') = 180007 ]]
sql -c "CREATE ROLE observer; REVOKE CREATE ON SCHEMA public FROM PUBLIC"
for n in 0 1 2 3; do
  sql -c "CREATE SCHEMA s$n; CREATE TABLE s$n.base(id int PRIMARY KEY, part int, UNIQUE(part,id));
          INSERT INTO s$n.base VALUES(1,2); GRANT USAGE ON SCHEMA s$n TO observer"
done
for n in 0 1 2 3; do
  m=$(((n+1)%4))
  sql -c "CREATE TABLE s$n.local_child(p int REFERENCES s$n.base(id));
          CREATE TABLE s$n.remote_child(p int REFERENCES s$m.base(id));
          CREATE TABLE s$n.pair(a int,b int,FOREIGN KEY(a,b) REFERENCES s$n.base(part,id));
          CREATE TABLE s$n.\"Заказ\"(\"Код\" int REFERENCES s$m.base(id));
          CREATE TABLE s$n.unrelated(id int);
          GRANT SELECT ON ALL TABLES IN SCHEMA s$n TO observer"
  printf '%s\n' "s$n|local_child|p|s$n|base|id" "s$n|remote_child|p|s$m|base|id" \
      "s$n|pair|a|s$n|base|part" "s$n|pair|b|s$n|base|id" "s$n|Заказ|Код|s$m|base|id" >> manifest
done
sort manifest > full
grep -Fv '|s0|base|' full > restricted
[[ $(wc -l < full) = 20 && $(wc -l < restricted) = 15 ]]
cat > paired.sql <<'SQL'
SELECT ns.nspname,child.relname,ca.attname,ps.nspname,parent.relname,pa.attname
FROM pg_constraint c
JOIN pg_class child ON child.oid=c.conrelid
JOIN pg_namespace ns ON ns.oid=child.relnamespace
JOIN pg_class parent ON parent.oid=c.confrelid
JOIN pg_namespace ps ON ps.oid=parent.relnamespace
CROSS JOIN LATERAL unnest(c.conkey,c.confkey) AS k(src,dst)
JOIN pg_attribute ca ON ca.attrelid=child.oid AND ca.attnum=k.src
JOIN pg_attribute pa ON pa.attrelid=parent.oid AND pa.attnum=k.dst
WHERE c.contype='f' AND has_schema_privilege(ns.oid,'USAGE')
 AND has_schema_privilege(ps.oid,'USAGE') AND has_table_privilege(child.oid,'SELECT')
 AND has_table_privilege(parent.oid,'SELECT');
SQL
[[ $(sql -c 'SET ROLE observer; SELECT COUNT(*) FROM s0.base') = 1 ]]
for statement in 'UPDATE s0.base SET part=4' 'ALTER TABLE s0.base ADD COLUMN extra int'; do
  if sql -v VERBOSITY=verbose -c "SET ROLE observer; $statement" 2>denial; then exit 1; fi
  grep -q '42501' denial
done
for scope in owner full restricted; do
  expected=full
  role=postgres
  if [[ $scope != owner ]]; then role=observer; fi
  if [[ $scope = restricted ]]; then
    sql -c 'REVOKE SELECT ON s0.base FROM observer'
    expected=restricted
    if sql -v VERBOSITY=verbose -c 'SET ROLE observer; SELECT COUNT(*) FROM s0.base' 2>denial; then exit 1; fi
    grep -q '42501' denial
  fi
  for method in /author.sql paired.sql; do
    sql -c "SET ROLE $role" -f "$method" | sort -u > actual
    tp=$(comm -12 "$expected" actual | wc -l)
    fp=$(comm -13 "$expected" actual | wc -l)
    fn=$(comm -23 "$expected" actual | wc -l)
    echo "EVIDENCE FK $scope $method tp=$tp fp=$fp fn=$fn"
    if [[ $method = paired.sql ]]; then cmp "$expected" actual; fi
  done
done
echo 'EVIDENCE ROLE count=1 denied=3'
