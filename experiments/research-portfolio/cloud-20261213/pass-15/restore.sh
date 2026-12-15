#!/usr/bin/env bash
# Only a new networkless tmpfs cluster, including all backup material.
set -euo pipefail
export PGHOST=/tmp PGPORT=55432 PGUSER=postgres PGDATA=/tmp/source LC_ALL=C
unset PGDATABASE
[[ $EUID -ne 0 && ! -e "$PGDATA" ]]
cd /tmp
initdb --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject -U postgres >/dev/null
boot() {
    PGDATA="/tmp/$1"
    pg_ctl -l "/tmp/$1.log" -o "-c listen_addresses='' -k /tmp -p 55432 -c shared_buffers=32MB -c autovacuum=off -c summarize_wal=on" -w start || {
        tail -10 "/tmp/$1.log" >&2
        exit 1
    }
}
stop() { pg_ctl -m fast -w stop; }
sql() { psql -X -v ON_ERROR_STOP=1 -Atq -d "$1" -c "$2"; }
hash() { sha256sum | cut -d' ' -f1; }
oracle() {
    awk -v stage="$1" 'BEGIN {
        for(i=1; i<=1000; i++) {
            if(stage==2 && i%5==0) continue
            print i "|" ((stage>0 && i%2==0) ? "new" : "old") i
        }
        if(stage==2) print "1001|extra"
    }' | hash
}
check_rows() {
    local actual
    actual=$(sql "$1" "SELECT id,v FROM fixture ORDER BY id" | hash)
    [[ $actual == "$(oracle "$2")" ]]
    echo "EVIDENCE BACKUP rows $1 $2 $actual"
}
boot source
trap 'if pg_ctl status >/dev/null; then stop; fi' EXIT
[[ $(sql postgres 'SHOW server_version_num') == 180007 ]]
sql postgres 'CREATE ROLE inventory LOGIN; ALTER ROLE inventory SET default_transaction_read_only=on'
for db in positive control; do
    sql postgres "CREATE DATABASE $db"
    index='gist(v gist_trgm_ops)'
    if [[ $db == control ]]; then index='gin(v gin_trgm_ops)'; fi
    sql "$db" "CREATE EXTENSION pg_trgm; CREATE TABLE fixture(id int PRIMARY KEY,v text);
        INSERT INTO fixture SELECT i,'old'||i FROM generate_series(1,1000) i;
        CREATE INDEX ix ON fixture USING $index"
    check_rows "$db" 0
done
backup() {
    local dest=$1
    shift
    pg_basebackup -D "$dest" -c fast -X stream --manifest-checksums=SHA256 "$@"
    pg_verifybackup "$dest"
    echo "EVIDENCE BACKUP bytes $dest $(du -sb "$dest" | cut -f1)"
}
backup full
for db in positive control; do
    sql "$db" "UPDATE fixture SET v='new'||id WHERE id%2=0"
    check_rows "$db" 1
done
backup middle --incremental=full/backup_manifest
for db in positive control; do
    sql "$db" "DELETE FROM fixture WHERE id%5=0; INSERT INTO fixture VALUES(1001,'extra')"
    check_rows "$db" 2
done
backup final --incremental=middle/backup_manifest
stop
if pg_combinebackup -o incomplete full final >missing.log 2>&1; then exit 1; fi
grep -Ei 'incremental|start LSN|backup|previous' missing.log
start=$(date +%s%N)
pg_combinebackup --manifest-checksums=SHA256 -o assembled full middle final
echo "EVIDENCE BACKUP combine_us $((($(date +%s%N)-start)/1000))"
pg_verifybackup assembled
inventory() {
    local db=$1 expected=$2 a b missing
    [[ $(PGUSER=inventory sql "$db" 'SHOW transaction_read_only') == on ]]
    a=$(PGUSER=inventory sql "$db" "SELECT EXISTS(SELECT FROM pg_extension WHERE extname='pg_trgm')")
    b=$(PGUSER=inventory sql "$db" "SELECT EXISTS(
        SELECT FROM pg_index i JOIN pg_opclass c ON c.oid=ANY(i.indclass)
        JOIN pg_am m ON m.oid=c.opcmethod WHERE i.indrelid='fixture'::regclass
        AND i.indisvalid AND m.amname='gist' AND c.opcname='gist_trgm_ops')")
    missing=$(PGUSER=inventory sql "$db" 'SELECT true WHERE false')
    echo "EVIDENCE TRGM $db $a $b ${missing:-UNKNOWN}"
    [[ $a == t && $b == "$expected" && ${missing:-UNKNOWN} == UNKNOWN ]]
}
for arm in full assembled; do
    boot "$arm"
    stage=0
    if [[ $arm == assembled ]]; then stage=2; fi
    for db in positive control; do
        check_rows "$db" "$stage"
        [[ $(sql "$db" "SELECT indisvalid FROM pg_index WHERE indexrelid='ix'::regclass") == t ]]
        [[ $(sql "$db" "SET enable_seqscan=off; SELECT id FROM fixture WHERE v LIKE '%old111%'") == 111 ]]
        [[ $(sql "$db" "SET enable_seqscan=off; SELECT count(*) FROM fixture WHERE v LIKE '%new%'") == $((stage*200)) ]]
    done
    inventory positive t
    inventory control f
    stop
done
# Alter one byte only on the already-consumed disposable incremental backup.
printf '17\n' > middle/PG_VERSION
if pg_verifybackup middle >changed.log 2>&1; then exit 1; fi
grep -i 'PG_VERSION' changed.log
echo 'EVIDENCE BACKUP missing_and_changed_rejected'
