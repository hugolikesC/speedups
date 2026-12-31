"""Offline acceptance checks for the released source, SQL and optional executable."""
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from joins import join_totals, join_sql, pack_join, unpack_totals


def cases():
    yield "booking", ((((2,7,0,4),(3,8,0,4)), ((3,7,0,0),(-3,7,0,0)),
                       ((2,7,0,0),(4,7,0,0))), ((0,1,1),(0,1,1)), 3), ((4,4,0),)
    yield "labels", ((((-7,-6,0,0),(4,3,1,2),(9,-6,0,2)),), (), 1), ((-6,2,2),(3,1,4))
    yield "empty", ((((7,0,0,0),),()), ((0,1,2),), 2), ()
    child=tuple(((1,0,-1,2)[i%4],7,0,0) for i in range(64))
    yield "many", ((((2,7,3,0),),)+(child,)*4, ((0,1,1),)*4, 2), ((3,64**4,2*32**4),)


def run(binary):
    if not __debug__:
        raise RuntimeError("enable assertions")
    for name, args, expected in cases():
        assert join_totals(*args)==expected
        assert join_totals(*args,check=False)==expected
        job=ROOT/"examples"/(name+".jt")
        assert job.read_bytes()==pack_join(*args)
        result=(ROOT/"examples"/(name+".out")).read_bytes()
        assert unpack_totals(result)==expected
        db=sqlite3.connect(":memory:")
        try:
            tables,edges,group=args
            for i,rows in enumerate(tables):
                db.execute(f"CREATE TABLE t{i}(w INTEGER,k1 INTEGER,k2 INTEGER,k3 INTEGER)")
                db.executemany(f"INSERT INTO t{i} VALUES (?,?,?,?)",rows)
            sql=join_sql(edges,group)
            assert tuple(db.execute(sql))==expected
            assert sql+"\n"==(ROOT/"examples"/(name+".sql")).read_text()
        finally:
            db.close()
        if binary:
            got=subprocess.run([binary.resolve(),"CR",job], capture_output=True, check=True, timeout=20)
            assert got.stdout==result and not got.stderr
        print(name,expected)


if __name__=="__main__":
    run(Path(sys.argv[1]) if len(sys.argv)>1 else None)
