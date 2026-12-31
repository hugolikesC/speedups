"""Public restricted-sum API. All inputs are local synthetic records."""
from itertools import product
import random
import unittest
from unittest.mock import patch
from speedups.accelerator import Accelerator
from speedups.sum_query import sum_query, sum_product, grouped_totals

A=((2,1,4,77),(-9,3,5,33),(8,1,2,-57))
B=((3,2,2,4),(-7,1,-2,3),(9,1,4,5))
C=((1,0,3,2),(0,1,0,4))
DATA=dict(A=A,B=B,C=C)
SOURCE="sum((a[0]-b[2])*c[0] for a in A for b in B if b[1]<=a[1] for c in C if a[2]!=c[3])"
EXPECTED=sum((a[0]-b[2])*c[0] for a in A for b in B if b[1]<=a[1] for c in C if a[2]!=c[3])
EXPR=("*",("-",("col",0,0),("col",1,2)),("col",2,0))
EDGES=((0,1,">=",1),(0,2,"!=",3))


class SumTests(unittest.TestCase):
    def test_routes(self):
        for mode in ("auto","reuse","direct"):
            for verify in (True,False):
                engine=Accelerator(strategy=mode,verify=verify)
                self.assertEqual(engine.sum_query(SOURCE,DATA),EXPECTED)
                self.assertEqual(engine.grouped_totals((A,B,C),EDGES,0,EXPR),
                                 grouped_totals((A,B,C),EDGES,0,EXPR))
                self.assertEqual(engine.sum_product((A,B,C),EXPR),
                                 sum((a[0]-b[2])*c[0] for a in A for b in B for c in C))
                self.assertEqual(engine.join_totals((A,B),((0,1,1),),1),((1,4,20),))
        self.assertEqual(sum_query(SOURCE,DATA,check=False),EXPECTED)
        self.assertEqual(sum_query("sum(9 for a in A for b in B)",DATA),81)
        self.assertEqual(sum_query("sum(-2 for a in A for b in B if b[0]>a[2])",DATA),
                         sum(-2 for a in A for b in B if b[0]>a[2]))

    def test_enormous(self):
        tables=(((3,2,7,11),)*4096,)*8
        edges=((0,1,"<",2),)*7
        expr=("*",("col",5,0),("-",("col",0,2),("col",0,3)))
        expected=-12*4096**8
        for engine in (Accelerator(verify=True),Accelerator(strategy="direct")):
            self.assertEqual(engine.sum_product(tables,expr),expected)
            self.assertEqual(engine.grouped_totals(tables,edges,1,expr),((2,4096**8,expected),))
        self.assertEqual(sum_product((A,()),42),0)
        self.assertEqual(sum_query(SOURCE,dict(DATA,C=())),0)

    def test_comparisons(self):
        rng=random.Random(446810)
        for _ in range(70):
            def rows():
                return tuple(tuple(rng.randint(-2,2) for j in range(4)) for i in range(rng.randint(0,6)))
            x,y=rows(),rows()
            for op,flip,cmp in (("==","==",int.__eq__),("!=","!=",int.__ne__),
                                (">","<",int.__gt__),(">=","<=",int.__ge__),
                                ("<",">",int.__lt__),("<=",">=",int.__le__)):
                goal=sum((a[3]-b[1])*a[0] for a,b in product(x,y) if cmp(a[2],b[0]))
                for term in (f"a[2]{op}b[0]",f"b[0]{flip}a[2]"):
                    query=f"sum((a[3]-b[1])*a[0] for a in X for b in Y if {term})"
                    out=sum_query(query,dict(X=x,Y=y))
                    self.assertIs(type(out),int)
                    self.assertEqual(out,goal)

    def test_no_execution(self):
        invalid=("a[0]", "sum([v for v in A])", "sum(x[1] for x in A if x[1])",
                 "sum(0 for x in A for y in A)", "sum(0 for x in A for x in B)",
                 "sum(y[1] for x in A)", "sum(0 for x in A for y in B if y[1]==y[0])",
                 "sum(0 for x in A for y in B if x[0]!=y[0] if x[1]==y[1])",
                 "sum(x[2] / x[1] for x in A)", "sum(2**3 for x in A)",
                 "sum(x[4] for x in A)", "sum(x[-1] for x in A)",
                 "sum(abs(x[0]) for x in A)", "sum(x.field for x in A)",
                 "sum(1.0 for x in A)", "sum(True for x in A)", "sum(x[0] for x in X)",
                 "sum(x[0] for x in A)\n", "sum(x[0] for x in A) # text",
                 "sum(1000001 for x in A)", "sum(3 for a in A for b in B if a[0]<b[1]<a[3])",
                 "sum(3 for a in A for b in B if a[0] is b[1])", "sum(",
                 "sum(a[0] for a in A, 1)", "sum(0 for sum in A)",
                 "sum(0 for a in A for b in B if a[0]==c[1] for c in C)")
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                sum_query(value,DATA)
        class Observe:
            def __iter__(self):
                raise AssertionError("a user object was iterated")
        with self.assertRaises(ValueError):
            sum_query("sum(a[0] for a in A)",dict(A=Observe()))

    def test_reject_invalid(self):
        for bad in (True, "2", (), ("+",0), ("col",0,4), ("col",False,1), ("?",0,0)):
            with self.assertRaises(ValueError):
                sum_product((A,),bad)
        with self.assertRaises(ValueError):
            grouped_totals((A,B),((1,0,"*",0),),0,3)
        with self.assertRaises(ValueError):
            sum_product((((False,0,0,0),),),1)
        with self.assertRaises(ValueError):
            sum_product((((1,0,0,1000001),),),1)
        deep=1
        for _ in range(32):
            deep=("+",deep,1)
        with self.assertRaises(ValueError):
            sum_product((A,),deep)
        many=("+",1,1)
        for _ in range(8):
            many=("*",many,("+",1,1))
        with self.assertRaises(ValueError):
            sum_product((A,),many)
        with self.assertRaises(ValueError):
            grouped_totals((A,),(),0,many)

    def test_verify(self):
        with patch("speedups._groups.solve",return_value=((0,1,99),)):
            with self.assertRaises(AssertionError):
                Accelerator(verify=True).grouped_totals((A,B,C),EDGES,0,EXPR)
        with patch("speedups._moments.solve",return_value=999):
            with self.assertRaises(AssertionError):
                Accelerator(verify=True).sum_product((A,B,C),EXPR)


if __name__=="__main__":
    unittest.main()
