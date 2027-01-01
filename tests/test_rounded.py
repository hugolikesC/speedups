"""Checked cubic totals and source expressions over a single rounded line."""
from random import Random
import unittest

from speedups.accelerator import Accelerator
from speedups.rounded import rounded_query, rounded_sum
from speedups._rounded_query import read

LIMIT = 10**15
UNIT = (0, 0, 1) + (0,) * 7
PACK = "sum(((items+x+box-1)//box)*(price+rise*x) for x in range(n))"
PARAMS = dict(n=5, items=9, box=5, price=10, rise=2)


def simple(n, a, b, d, c):
    total = 0
    for x in range(n):
        y = (a*x + b)//d
        total += (c[0] + c[1]*x + c[2]*y + c[3]*x*x + c[4]*x*y + c[5]*y*y +
                  c[6]*x*x*x + c[7]*x*x*y + c[8]*x*y*y + c[9]*y*y*y)
    return total


def query(expr):
    return "sum(" + expr + " for x in range(n))"


class RoundedTests(unittest.TestCase):
    def test_public_examples(self):
        args = (5, 1, 13, 5, (0, 0, 10, 0, 2) + (0,)*5)
        self.assertEqual(read(PACK, PARAMS), args)
        want = 20 + 24 + 42 + 48 + 54
        self.assertEqual(rounded_sum(*args), want)
        self.assertEqual(rounded_query(PACK, PARAMS), want)
        for mode in ("direct", "auto", "reuse"):
            for verify in (False, True):
                engine = Accelerator(strategy=mode, verify=verify)
                self.assertEqual(engine.rounded_sum(*args), want)
                self.assertEqual(engine.rounded_query(PACK, PARAMS), want)
                self.assertEqual(engine.rounded_query(PACK, dict(PARAMS, n=0)), 0)

    def test_signed_intercepts_and_all_degrees(self):
        rand = Random(174028)
        solver = Accelerator(verify=True).rounded_sum
        for i in range(550):
            n = rand.choice((0, 1, 2, 3, 8, 64, 117))
            d = rand.choice((1, 2, 13, 4051, LIMIT, rand.randrange(1, LIMIT)))
            a = rand.choice((d, -d, d-1, 0, -1, 1, LIMIT, -LIMIT, rand.randint(-LIMIT, LIMIT)))
            b = rand.choice((d, -d, 0, 1, -1, LIMIT, -LIMIT, rand.randint(-LIMIT, LIMIT)))
            if i % 3 == 0:
                c = tuple(-1000000 * (j == i % 10) for j in range(10))
            else:
                c = tuple(rand.randint(-1000000, 1000000) for _ in range(10))
            self.assertEqual(solver(n, a, b, d, c), simple(n, a, b, d, c))

    def test_huge_lines_and_differences(self):
        solver = Accelerator(verify=True).rounded_sum
        n = LIMIT
        pairs = n*(n-1)//2
        self.assertEqual(solver(n, -LIMIT, LIMIT, 1, UNIT), LIMIT*(n-pairs))
        self.assertEqual(solver(n, -1, 0, 1, (0,)*9+(1,)), -pairs*pairs)
        self.assertEqual(solver(n, 1, 0, 2, UNIT), (n//2)*(n//2-1))
        c = (1, -2, 1000000, -4, 5, -6, 7, 8, -9, -1000000)
        for a, b, d in ((-LIMIT, -LIMIT, 1), (-806515533049393, -1, 498454011879264),
                        (295764416920441, LIMIT, 478544560574293), (0, -17, 19)):
            x = n-1
            y = (a*x+b)//d
            term = (1 - 2*x + 1000000*y - 4*x*x + 5*x*y - 6*y*y +
                    7*x**3 + 8*x*x*y - 9*x*y*y - 1000000*y**3)
            self.assertEqual(solver(n, a, b, d, c)-solver(n-1, a, b, d, c), term)

    def test_query_normalization(self):
        params = dict(n=71, a=-5, b=3, d=7)
        variants = ("((a*x+b)//d)", "((b+x*a)//(+d))", "((-(-a)*x+b)//d)")
        for y in variants:
            expr = f"({y}-x)**3 + 2*{y} - (b+a*x)//d + {y}**0"
            answer = sum((((-5*x+3)//7)-x)**3 + (-5*x+3)//7 + 1 for x in range(71))
            self.assertEqual(rounded_query(query(expr), params), answer)
        self.assertEqual(rounded_query(query("x//2 - x//2"), {"n": LIMIT}), 0)
        self.assertEqual(rounded_query(query("(2-3*x)//4 - (10-15*x)//20"), {"n": LIMIT}), 0)
        with self.assertRaises(ValueError):
            rounded_query(query("(2-3*x)//4 - (11-15*x)//20"), {"n": 1})
        self.assertEqual(rounded_query(query("(-7)//3"), {"n": LIMIT}), -3*LIMIT)

    def test_reject_bad_typed_requests(self):
        class Int(int):
            pass

        class Tuple(tuple):
            pass

        for pos, invalid in enumerate(((True, Int(1), -1, LIMIT+1), (None, True, -LIMIT-1),
                                       (False, 0.0, LIMIT+1), (0, -1, True, LIMIT+1),
                                       (list(UNIT), Tuple(UNIT), UNIT[:-1], UNIT+(1,), (False,)*10,
                                        (1000001,)*10, (-1000001,)*10, (Int(0),)*10))):
            for value in invalid:
                args = [0, 1, 0, 2, UNIT]
                args[pos] = value
                for f in (rounded_sum, Accelerator(strategy="direct").rounded_sum):
                    with self.assertRaises((TypeError, ValueError)):
                        f(*args)

    def test_reject_bad_source_even_at_zero_length(self):
        for expr in ("x", "x/2", "x//0", "x//-1", "x//x", "x//2 + x//3", "(x*x)//3",
                     "x//2 + (x+1)//2", "x//(x//3)", "(x//2)//3", "1//2 + n",
                     "x//2 + True", "x//2 if x else 3", "sum(x)//2", "f(x)//2",
                     "x//2 + (x//2)**4", "(x//2)**-1", "x**3*(x//2)", "(x//2)**(1+2)",
                     "x//0xA", "x//00", "x//1_0", "x//2+1000001", "x//1000000000000001",
                     "0*(x//0)", "0*(x//2+x//3)", "x//2+1000000000000000**3*1000000000000000**3",
                     "+"*25+"x//2", "x//2 + " + " + ".join(["1"]*105)):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                rounded_query(query(expr), {"n": 0})
        for source in (None, "", "x"*1025, "sum(x//2 for t in range(n))", "x//2",
                       "sum(x//2 for x in range(n) if x)", "sum(x//2 for x in range(2))",
                       "sum(x//2 for x in range(n) for x in range(n))", "sum(ｘ//2 for x in range(n))"):
            with self.assertRaises((ValueError, TypeError)):
                rounded_query(source, {"n": 0})

    def test_reject_parameters(self):
        for params in (False, {}, {"m": 4}, {"n": -1}, {"n": 0, "z": 1}, {"n": 4.0},
                       {"n": 0, 1: 1}, {"n": 0, "x": 2}, {"n": 0, "sum": 2},
                       {"n": 0, "_a": 1}, {"n": 0, "q": LIMIT+1}, {"n": True}):
            with self.assertRaises((ValueError, TypeError)):
                rounded_query(query("x//2"), params)
        for key in ("abs", "max", "exit", "sentinel", "range", "sum", "x", "for", "False"):
            with self.assertRaises(ValueError):
                rounded_query(query("x//"+key), {"n": 0, key: 1})
        with self.assertRaises(ValueError):
            rounded_query(query("x//2 + x**k"), {"n": 0, "k": 2})


    def test_short_reader_precedence_and_fallback(self):
        from speedups._round_fast import _try_read, read as fast
        self.assertEqual(_try_read(PACK, PARAMS), read(PACK, PARAMS))
        for text in (f"({PACK})", "sum(((x//2) for x in range(n)))",
                     query("("*165+"x//2"+")"*165)):
            params = PARAMS if "items" in text else {"n": 9}
            self.assertIsNone(_try_read(text, params))
            self.assertEqual(fast(text, params), read(text, params))
            self.assertEqual(rounded_query(text, params), rounded_sum(*read(text, params)))
        for term in ("-x**2+(x//2)**2", "(-x)**2+-(x//2)**(3)", "(x//2)**0",
                     "(-2*x+2)//4 * x - (-x+1)//2", "x//2-(x//2)**1", "x//2+2**3*x"):
            text = query(term)
            self.assertEqual(_try_read(text, {"n": 13}), read(text, {"n": 13}))
            self.assertEqual(fast("  "+text+"  ", {"n": 13}), read(text, {"n": 13}))

    def test_short_reader_observes_expression_limits(self):
        from speedups._round_fast import read as fast
        for term in ("x//2 + x**2**1", "x//2 + 00", "x//2 + 2_0", "x//2 + 0x1",
                     "x//2 + n", "x//2 + 1//2", "x//2.0", "x//(2+(x//2)*0)",
                     "x//2+x**-1", "x//2-"+"-"*24+"1", "x//2+(x//3)**0",
                     "x//2+1000001", "x//2+1000000000000001*0"):
            for fn in (read, fast):
                with self.assertRaises(ValueError, msg=term):
                    fn(query(term), {"n": 0})
        # Balanced tree has legal depth but exceeds the number of nodes.
        term = "x//2"
        for _ in range(6):
            term = "("+term+"+"+term+")"
        for fn in (read, fast):
            with self.assertRaises(ValueError):
                fn(query(term), {"n": 0})

    def test_short_reader_keeps_general_parser_lazy(self):
        import subprocess
        import sys
        from pathlib import Path
        import speedups
        program = """
import sys
sys.path.insert(0, sys.argv[1])
from speedups.rounded import rounded_query
expr = 'sum(x//2 for x in range(n))'
assert rounded_query(expr, {'n': 10}) == 20
assert 'speedups._rounded_query' not in sys.modules
assert 'speedups._conditional' not in sys.modules
assert rounded_query('('+expr+')', {'n': 10}) == 20
assert 'speedups._rounded_query' in sys.modules
"""
        subprocess.run([sys.executable, "-IBS", "-bb", "-c", program,
                        str(Path(speedups.__file__).resolve().parent.parent)], check=True)


if __name__ == "__main__":
    unittest.main()
