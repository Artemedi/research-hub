#!/usr/bin/env bash
# Synthetic configuration only. Run inside the isolated CI container.
set -euo pipefail
export PGHOST=/tmp PGPORT=55432 PGUSER=postgres PGDATA=/tmp/pgdata
unset PGDATABASE
[[ $EUID -ne 0 && ! -e "$PGDATA" ]]
initdb --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject -U postgres >/dev/null
pg_ctl -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -p 55432 -c shared_buffers=32MB -c autovacuum=off" -w start
trap 'pg_ctl -m fast -w stop' EXIT
query() { psql -X -v ON_ERROR_STOP=1 -Atq -d postgres -c "$1"; }
version=$(query 'SHOW server_version_num')
echo "EVIDENCE VERSION $version target=$1"
[[ "$version" = "$1" ]]
legacy=io_workers
modern='io_max_workers io_min_workers io_worker_idle_timeout io_worker_launch_interval'
expected=$legacy
if [[ $version = 190000 ]]; then expected=$modern; fi
# Collect the whole catalog independently of the query predicates below.
query "SELECT name, setting, unit FROM pg_settings ORDER BY name COLLATE \"C\"" > /tmp/all
grep -E '^io_[^|]*worker[^|]*\|' /tmp/all > /tmp/truth
cut -d"|" -f1 /tmp/truth
[[ $(cut -d'|' -f1 /tmp/truth | xargs) = "$expected" ]]
query "SELECT name, setting, unit FROM pg_settings WHERE name='io_workers'" > /tmp/a
query "SELECT name, setting, unit FROM pg_settings WHERE
  CASE WHEN current_setting('server_version_num')::int >= 190000 THEN
    name IN ('io_min_workers','io_max_workers','io_worker_idle_timeout','io_worker_launch_interval')
  ELSE name='io_workers' END ORDER BY name COLLATE \"C\"" > /tmp/b
[[ $(query "SELECT count(*) FROM pg_settings WHERE name='io_worker_no_such_setting'") = 0 ]]
cmp /tmp/truth /tmp/b
if [[ $version = 190000 ]]; then [[ ! -s /tmp/a ]]; else cmp /tmp/truth /tmp/a; fi
echo "EVIDENCE SETTINGS $version truth=$(wc -l < /tmp/truth) a=$(wc -l < /tmp/a) b=$(wc -l < /tmp/b)"
sed 's/^/EVIDENCE GUC /' /tmp/truth
