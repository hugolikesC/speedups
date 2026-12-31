"""Public tree-join operations including the checked and SQL paths."""
from itertools import product
import random
import sqlite3
import unittest

from speedups.joins import join_sql, join_totals, pack_join, unpack_totals


def exhaustive(tables, edges, group):
    sums = {}
    for rows in product(*tables):
        if any(rows[p][a]!=rows[i][b] for i,(p,a,b) in enumerate(edges,1)):
            continue
        total = 1
        for r in rows:
            total *= r[0]
        key = rows[0][group]
        n,w = sums.get(key,(0,0))
        sums[key] = n+1,w+total
    return tuple((k,*sums[k]) for k in sorted(sums))


def query(tables, edges, group):
    db=sqlite3.connect(":memory:")
    try:
        for i,t in enumerate(tables):
            db.execute(f"CREATE TABLE t{i}(w INTEGER,k1 INTEGER,k2 INTEGER,k3 INTEGER)")
            db.executemany(f"INSERT INTO t{i} VALUES (?,?,?,?)", t)
        return tuple(db.execute(join_sql(edges,group)))
    finally:
        db.close()


class JoinTests(unittest.TestCase):
    def test_duplicates_and_cancellation(self):
        rows=(((2,7,0,4),(3,8,0,4)),((3,7,0,0),(-3,7,0,0)),((2,7,0,0),(2,7,0,0)))
        edges=((0,1,1),(0,1,1))
        self.assertEqual(join_totals(rows,edges,3),((4,4,0),))
        self.assertEqual(query(rows,edges,3),((4,4,0),))
        self.assertEqual(join_totals((rows[0],(),rows[2]),edges,3),())

    def test_small_exact(self):
        rng=random.Random(18522)
        for _ in range(210):
            n=rng.randint(1,6)
            tables=tuple(tuple(tuple(rng.randint(-2,2) for _ in range(4))
                               for _ in range(rng.choice((0,1,2,3,3)))) for _ in range(n))
            edges=tuple((rng.randrange(i),rng.randint(1,3),rng.randint(1,3)) for i in range(1,n))
            args=tables,edges,rng.randint(1,3)
            expected=exhaustive(*args)
            self.assertEqual(expected,join_totals(*args))
            self.assertEqual(expected,join_totals(*args,check=False))
            self.assertEqual(expected,query(*args))

    def test_protocol(self):
        case=(((2,7,0,-4),),((3,7,0,0),)),((0,1,1),),3
        self.assertEqual(pack_join(*case),bytes.fromhex(
            "4a543031 0203 000101 01000000 02000000 07000000 00000000 fcffffff "
            "01000000 03000000 07000000 00000000 00000000"))
        raw=b"\xfc\xff\xff\xff"+(1).to_bytes(16,"little")+(-6).to_bytes(16,"little",signed=True)
        self.assertEqual(unpack_totals(raw),((-4,1,-6),))
        self.assertEqual(unpack_totals(b""),())
        for bad in (b"x",bytes(36),raw+raw,raw[1:],None):
            with self.assertRaises(ValueError):
                unpack_totals(bad)

    def test_signed_limits(self):
        t=((-2147483648,-2147483648,0,1),(2147483647,2147483647,0,1))
        self.assertEqual(join_totals((t,),(),1),((-2147483648,1,-2147483648),
                                                (2147483647,1,2147483647)))
        data=(((1024,1,0,0),),)*12
        edges=((0,1,1),)*11
        self.assertTrue(pack_join(data,edges,1))
        large=(data[0]*2,)+data[1:]
        with self.assertRaises(OverflowError):
            pack_join(large,edges,1)
        self.assertEqual(join_totals(large,edges,1),((1,2,1<<121),))

    def test_bad_inputs(self):
        row=((1,2,3,4),)
        for bad in (None,(row,row),(),(((),),),([[1,2,3,4]],),
                    (((1,True,3,4),),),(((2**31,0,0,0),),),(row*32769,)):
            with self.assertRaises(ValueError):
                join_totals(bad,(),1)
        for edges,group in (((),0), ((),True), (((1,2,3),),2),
                            (((0,2,0),),2), (((0,2,1),)*12,1), (("x",),1)):
            with self.assertRaises(ValueError):
                join_sql(edges,group)
        with self.assertRaises(TypeError):
            join_totals((row,),(),1,check=1)


if __name__=="__main__":
    unittest.main()
