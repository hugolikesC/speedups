"""Public operations for conditional totals and signed event durations."""
from collections import Counter
from operator import lt, le, eq, ne, ge, gt
from random import Random
import unittest

from speedups.accelerator import Accelerator
from speedups.piecewise import piecewise_sum, conditional_sum
from speedups.event_load import load_histogram


SOURCE = "sum((x+1 if a*x*x+b*x+c<0 else 2) for x in range(n))"
PARAMS = dict(n=5, a=1, b=0, c=-9)


class ConditionalTests(unittest.TestCase):
    def test_examples(self):
        expr = ("if", "<", 1, 0, -9, ("+", "x", 1), 2)
        self.assertEqual(conditional_sum(SOURCE, PARAMS), 10)
        self.assertEqual(piecewise_sum(5, expr), 10)
        for mode in ("auto", "direct", "reuse"):
            engine = Accelerator(strategy=mode, verify=True)
            self.assertEqual(engine.conditional_sum(SOURCE, PARAMS), 10)
            self.assertEqual(engine.piecewise_sum(5, expr), 10)
            self.assertEqual(engine.conditional_sum(SOURCE, dict(PARAMS, n=0)), 0)
            self.assertEqual(engine.piecewise_sum(10**15, "x"), (10**15-1)*10**15//2)
            self.assertEqual(engine.conditional_sum("sum(-3 for x in range(n))", {"n": 4}), -12)

    def test_all_comparisons_and_both_signs(self):
        rng = Random(765883)
        engine = Accelerator(verify=True)
        for symbol, test in zip(("<", "<=", "==", "!=", ">=", ">"), (lt, le, eq, ne, ge, gt)):
            source = "sum((x*x - f if aa*x*x+b*x+c " + symbol + " 0 else -8)*x for x in range(n))"
            for i in range(90):
                a = rng.randrange(-4, 5)
                b = rng.randrange(-18, 19)
                c = rng.randrange(-60, 61)
                n = rng.randrange(80)
                f = rng.randrange(-20, 21)
                z = sum((x*x-f if test(a*x*x+b*x+c, 0) else -8)*x for x in range(n))
                params = dict(n=n, aa=a, b=b, c=c, f=f)
                original = params.copy()
                self.assertEqual(engine.conditional_sum(source, params), z)
                self.assertEqual(params, original)

    def test_separated_equalities_and_tangencies(self):
        n = 10**15
        k = n-2
        engine = Accelerator(verify=True)
        for a, b in ((k, k), (k, k+1), (k, n), (n, n), (-1, 0)):
            expr = ("if", "==", 1, -a-b, a*b, "x", -1)
            z = -n + sum(r+1 for r in {a, b} if 0 <= r < n)
            self.assertEqual(engine.piecewise_sum(n, expr), z)
        node = ("if", ">", -1, 4, 0, "x", 1)
        for _ in range(3):
            node = ("*", node, node)
        self.assertEqual(engine.piecewise_sum(n, node), n-3+1+2**8+3**8)

    def test_bad_trees(self):
        nested = "x"
        for _ in range(24):
            nested = ("+", 1, nested)
        wide = 1
        for _ in range(6):
            wide = ("+", wide, wide)
        high = "x"
        for _ in range(8):
            high = ("*", high, "x")
        for node in ((), None, True, 2.0, "z", [], 1000001, ("/", 1, 2), ("+", 1),
                     nested, wide, high, ("if", "=", 1, 2, 3, 4, 5),
                     ("if", "<", 10**30+1, 2, 3, 4, 5), ("if", ">", 0, 2, False, 4, 5)):
            with self.assertRaises((TypeError, ValueError)):
                piecewise_sum(0, node)
        for n in (-1, 10**15+1, False, 0.0, "1"):
            with self.assertRaises((TypeError, ValueError)):
                piecewise_sum(n, "x")

    def test_names_independent_of_python_startup(self):
        for key in ("help", "quit", "license", "credits", "exit", "copyright", "sentinel"):
            with self.assertRaises(ValueError):
                conditional_sum(f"sum({key} for x in range(n))", {"n": 3, key: 2})

    def test_rejected_source(self):
        for source in ("", "x", "sum(i for i in range(n))", "sum(1 for x in range(0,n))",
                       "sum(1 for x in range(n) if x)", "sum(n for x in range(n))",
                       "sum(1 for x in range(n) for x in range(n))",
                       "sum((x if x<0 else 0) for x in range(n))", " "*1025, SOURCE+"\n"):
            with self.assertRaises(ValueError):
                conditional_sum(source, {"n": 9})
        for part in ("True", "0x10", "00", "1_0", "-x", "+1", "x**2", "1.5",
                     "x(1)", "1 if 0 else x", "1 if x==0 else x", "x//2", "x or 3"):
            with self.assertRaises(ValueError):
                conditional_sum("sum("+part+" for x in range(n))", {"n": 9})
        for source in (SOURCE.replace("b*x", "a*x"), SOURCE.replace("<0", "<1"),
                       SOURCE.replace("a*x*x", "x*x*a"), SOURCE.replace("<0", "<0<1")):
            with self.assertRaises(ValueError):
                conditional_sum(source, PARAMS)
        for bad in (dict(PARAMS, extra=1), dict(PARAMS, n=True), dict(PARAMS, c=10**30+1),
                    dict(PARAMS, a=1.0), dict(PARAMS, n=-1), {}, [], None):
            with self.assertRaises((TypeError, ValueError)):
                conditional_sum(SOURCE, bad)


class LoadTests(unittest.TestCase):
    def test_signed_gaps_and_cancellations(self):
        example = ((1, 5, 3), (4, 7, -4))
        want = ((-4, 2), (-1, 1), (0, 2), (3, 3))
        self.assertEqual(load_histogram(8, example), want)
        for mode in ("auto", "direct", "reuse"):
            solver = Accelerator(strategy=mode, verify=True).load_histogram
            self.assertEqual(solver(8, example), want)
            self.assertEqual(solver(0, ((0, 0, 3),)), ())
            self.assertEqual(solver(10**15, ()), ((0, 10**15),))
            self.assertEqual(solver(8, ((1, 7, 4), (1, 7, -4))), ((0, 8),))
            self.assertEqual(solver(8, ((0, 8, -1),)), ((-1, 8),))

    def test_tick_oracle(self):
        rng = Random(671023)
        solver = Accelerator(verify=True).load_histogram
        for i in range(500):
            end = rng.randrange(30)
            events = tuple((*sorted((rng.randint(0, end), rng.randint(0, end))), rng.randint(-12, 12))
                           for _ in range(rng.randrange(30)))
            counts = Counter(sum(w for a, b, w in events if a <= j < b) for j in range(end))
            self.assertEqual(solver(end, events), tuple(sorted(counts.items())))

    def test_large_level_table_and_limits(self):
        n = 9301
        events = tuple((i, n, 1) for i in range(n))
        expected = tuple((i+1, 1) for i in range(n))
        self.assertEqual(Accelerator(verify=True).load_histogram(n, events), expected)
        disjoint = tuple((i, i+1, i+1) for i in range(n))
        self.assertEqual(load_histogram(n, disjoint), expected)
        self.assertEqual(load_histogram(10**15, ((0, 10**15, -10**6),)*200000),
                         ((-200000*10**6, 10**15),))

    def test_idle_durations_across_histogram_flush(self):
        for k in (1, 4094, 4095, 4096):
            events = tuple((i, i+1, i+1) for i in range(k)) + (
                (k+1, k+3, 1), (k+1, k+2, -1), (k+2, k+2, 9))
            want = ((0, 3), (1, 2)) + tuple((i, 1) for i in range(2, k+1))
            self.assertEqual(Accelerator(verify=True).load_histogram(k+4, events), want)

    def test_rejection(self):
        for args in ((-1, ()), (True, ()), (10**15+1, ()), (1, []), (1, (1,)),
                     (1, ((0, 0),)), (1, ((1, 0, 3),)), (1, ((-1, 1, 4),)),
                     (1, ((0, 2, 3),)), (1, ((0, 1, 1000001),)), (1, ((0, 1, True),)),
                     (0, ((0, 0, 0),)*200001)):
            with self.assertRaises((TypeError, ValueError)):
                load_histogram(*args)


if __name__ == "__main__":
    unittest.main()
