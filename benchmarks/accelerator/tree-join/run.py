"""Single-file Python and SQLite controls. Accept only trusted JT01 input."""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import wire


def sqlite(query, tables, edges, group):
    import sqlite3
    db = sqlite3.connect(":memory:")
    try:
        for i, rows in enumerate(tables):
            db.execute(f"CREATE TABLE t{i}(w INTEGER,k1 INTEGER,k2 INTEGER,k3 INTEGER)")
            db.executemany(f"INSERT INTO t{i} VALUES (?,?,?,?)", rows)
        db.commit()
        return tuple(db.execute(query(edges, group)))
    finally:
        db.close()


def main(method, filename):
    with open(filename, "rb") as f:
        args = wire.unpack(f.read())
    folder, name = {"P": ("python","BD"), "S": ("sql","BO"), "Q": ("sql","BJ")}[method]
    sys.path.insert(0, os.path.join(ROOT, folder, name))
    import candidate
    if method == "P":
        result = candidate.solve(*args)
    else:
        result = sqlite(candidate.query, *args)
    sys.stdout.buffer.write(wire.encode(result))


if __name__=="__main__":
    main(*sys.argv[1:])
