"""Synthetic fixture rebuild vs in-memory backup. No project imports."""
import sqlite3
from time import perf_counter_ns

rows = [(i, f"ряд-{i}") for i in range(1, 20001)]


def prepare(arm):
    start = perf_counter_ns()
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys=ON")
    if arm == "backup":
        seed.backup(db)
    else:
        db.executescript("""
            CREATE TABLE items(id INTEGER PRIMARY KEY, label TEXT NOT NULL);
            CREATE TABLE links(id INTEGER PRIMARY KEY AUTOINCREMENT, parent REFERENCES items(id));
        """)
        db.executemany("INSERT INTO items VALUES (?,?)", rows)
        db.execute("INSERT INTO links(parent) SELECT id FROM items ORDER BY id")
        db.commit()
    print("EVIDENCE SQLITE", arm, (perf_counter_ns() - start) // 1000, "us", sqlite3.sqlite_version)
    return db


def check(db):
    assert db.execute("SELECT * FROM items ORDER BY id").fetchall() == rows
    assert db.execute("SELECT * FROM links ORDER BY id").fetchall() == [(i, i) for i, _ in rows]
    assert db.execute("SELECT * FROM sqlite_sequence").fetchall() == [("links", 20000)]
    assert db.execute("PRAGMA foreign_key_list(links)").fetchone()[2:5] == ("items", "parent", "id")
    assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='marker'").fetchall()


seed = prepare("seed")
for arm in ["rebuild", "backup", "backup", "rebuild"] * 2 + ["rebuild", "backup"]:
    trial = prepare(arm)
    check(trial)
    trial.executescript("""
        UPDATE items SET label='dirty' WHERE id=1;
        CREATE TABLE marker(i INTEGER);
        INSERT INTO links(parent) VALUES (1);
    """)
    assert trial.execute("SELECT max(id) FROM links").fetchone()[0] == 20001
    trial.close()
    check(seed)
seed.close()
print("EVIDENCE SQLITE clean=10 unchanged_seed=10")
