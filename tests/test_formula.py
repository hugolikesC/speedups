"""One Python-style sum dispatches to one of four integer calculations."""
from random import Random
import unittest

from speedups.accelerator import Accelerator
from speedups.formula import sum_formula

N = 10**15
RATE = "sum(x*x if x<cut else x+2 for x in range(n))"
ROUND = "sum(((items+x+box-1)//box)*(price+rise*x) for x in range(n))"
PAIR = "sum(1 for x in range(n) if x//2 > (x-1)//2)"
GRID = "sum(x*y for x in range(n) for y in range(h) if x+y <= limit)"


class FormulaTests(unittest.TestCase):
    def test_examples_and_strategies(self):
        examples = [
            (RATE,dict(n=5,cut=3),16),
            (ROUND,dict(n=5,items=9,box=5,price=10,rise=2),188),
            (PAIR,dict(n=N),N//2),
            (GRID,dict(n=8,h=8,limit=7),126),
            ("sum((x+1)**2 for x in range(n))",dict(n=5),55),
            ("sum(1 for x in range(n) for y in range(h))",dict(n=N,h=N),N*N),
            ("sum((x//2)**3 if x//2 == (x-1)//2 else 1 for x in range(n))",dict(n=7),13),
        ]
        for s,p,want in examples:
            self.assertEqual(sum_formula(s,p),want)
            for strategy in ("auto","reuse","direct"):
                for verify in (False,True):
                    engine = Accelerator(strategy=strategy,verify=verify)
                    self.assertEqual(engine.sum_formula(s,p),want)
                    self.assertEqual(engine.sum_formula(s,dict(p,n=0)),0)

    def test_signed_and_unequal_rates(self):
        engine = Accelerator(verify=True)
        source = ("sum(x*x*((a*x+b)//d) if (a*x+b)//d != (q*x+r)//h "
                  "else -((a*x+b)//d)**3 for x in range(n))")
        rng = Random(211411)
        for _ in range(164):
            a,b,q,r = [rng.randint(-92,109) for i in range(4)]
            d,h = rng.randint(1,48),rng.randint(1,33)
            p = dict(n=75,a=a,b=b,q=q,r=r,d=d,h=h)
            want = sum(x*x*((a*x+b)//d) if (a*x+b)//d != (q*x+r)//h
                       else -((a*x+b)//d)**3 for x in range(75))
            self.assertEqual(engine.sum_formula(source,p),want)

    def test_signs_powers_and_boundaries(self):
        fn = Accelerator(verify=True).sum_formula
        self.assertEqual(fn("sum(-x**2 for x in range(n))",{"n":4}),-14)
        self.assertEqual(fn("sum((-x)**2 for x in range(n))",{"n":4}),14)
        self.assertEqual(fn("sum((-x-1)//2 for x in range(n))",{"n":4}),-6)
        self.assertEqual(fn("sum(1 for x in range(n) if (x-17)**2 == 0)",{"n":N}),1)
        self.assertEqual(fn("sum(x for x in range(n) if x**2 <= 4)",{"n":N}),3)
        line = "sum((x-y)**2 for x in range(n) for y in range(h) if x == y+1)"
        self.assertEqual(fn(line,dict(n=N,h=N)),N-1)
        line = "sum(1 for x in range(n) for y in range(h) if x > y and x+y < n)"
        self.assertEqual(fn(line,dict(n=77,h=43)),sum(1 for x in range(77)
                                                       for y in range(43) if x>y and x+y<77))

    def test_reference_fallback_and_changes(self):
        fn = Accelerator(verify=True).sum_formula
        data = dict(n=8)
        self.assertEqual(fn(" ( "+PAIR+" ) ",data),4)
        self.assertEqual(fn("sum((large**3-large**3)+x for x in range(n))",dict(n=5,large=N)),10)
        self.assertEqual(fn(PAIR,data),4)
        data["n"] = 3
        self.assertEqual(fn(PAIR,data),2)
        self.assertEqual(data,{"n":3})

    def test_invalid_expressions(self):
        bad = [
            "sum(x for x in range(n) if 1 < x <= 10)", "sum(x for y in range(n))",
            "sum(y for x in range(n))", "sum(abs(x) for x in range(n))",
            "sum(1/2 for x in range(n))","sum(x%2 for x in range(n))",
            "sum((x*x)//2 for x in range(n))","sum(x//2+x//3 for x in range(n))",
            "sum(x//2//3 for x in range(n))","sum(1//0 for x in range(n))",
            "sum(x//-1 for x in range(n))","sum(x**4 for x in range(n))",
            "sum(x**2*x**2 for x in range(n))","sum(1000001 for x in range(n))",
            "sum(True for x in range(n))","sum(2**3**2 for x in range(n))",
            "sum(1 for x in range(n) if x//2 > 3)",
            "sum(x//3 for x in range(n) if x//2 > x//3)",
            "sum(9 if x<3 else 1//0 for x in range(n))",
            "sum(1 for x in range(n) if x*x*x > 5)","sum(0x10 for x in range(n))",
            "sum(1_0 for x in range(n))","sum(x for x in range(n)) + 1",
            "sum(2 for x in range(n) if x and x)","sum(ø for x in range(n))",
            "sum(1 for x in range(n))\n",""," "*1025,
        ]
        for s in bad:
            for fn in (sum_formula, Accelerator(strategy="direct").sum_formula):
                with self.assertRaises(ValueError,msg=s):
                    fn(s,{"n":0})
        for part in ("x!=y","x*y<3","x<y or x>2","x//2==y//3"," and ".join(["x==y"]*25)):
            with self.assertRaises(ValueError):
                sum_formula("sum(1 for x in range(n) for y in range(h) if "+part+")",dict(n=0,h=0))

    def test_strict_types_and_inputs(self):
        class I(int):
            pass

        class T(str):
            pass

        class D(dict):
            pass

        for p in ({"n":I(8)},D(n=8),{"n":True},{"n":9.0},{T("n"):0}):
            with self.assertRaises(TypeError):
                sum_formula(PAIR,p)
        for p in ({"n":-1},{"n":N+1},{"n":2,"unused":0},{"n":0,"x":5},{},
                  {"n":0,"sum":4},{"n":0,"range":9},{"n":0,"if":0}):
            with self.assertRaises(ValueError):
                sum_formula(PAIR,p)
        with self.assertRaises(TypeError):
            sum_formula(T(PAIR),{"n":3})


if __name__ == "__main__":
    unittest.main()
