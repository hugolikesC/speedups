"""Totals with changing rates on dates or rounded units."""
from operator import eq, ne, lt, le, gt, ge
from random import Random
import unittest

from speedups.tiered import tiered_sum
from speedups.accelerator import Accelerator

OPS = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
N = 10**15
H = 10**30
RATE = ("if", "x", "<", 0, 1, -2, 10, 12)
BILL = ("+", ("*", RATE, "y"), ("if", "y", ">=", 0, 1, -3, 5, 0))


def cost(tree, x, y):
    if type(tree) is int:
        return tree
    if type(tree) is str:
        return x if tree == "x" else y
    if tree[0] == "if":
        _, v, op, p, q, r, yes, no = tree
        t = x if v == "x" else y
        return cost(yes if OPS[op](p*t*t + q*t + r, 0) else no, x, y)
    a, b = (cost(child, x, y) for child in tree[1:])
    return a+b if tree[0] == "+" else a-b if tree[0] == "-" else a*b


def simple(n, a, b, d, expr):
    return sum(cost(expr, x, (a*x+b)//d) for x in range(n))


class TieredTests(unittest.TestCase):
    def test_quote_and_strategies(self):
        args = (5, 1, 13, 5, BILL)
        self.assertEqual(tiered_sum(*args), 20+20+41+41+41)
        for strategy in ("auto", "direct", "reuse"):
            for verify in (True, False):
                fn = Accelerator(verify=verify, strategy=strategy).tiered_sum
                self.assertEqual(fn(*args), 163)
                self.assertEqual(fn(0, -4, 3, 9, BILL), 0)
                self.assertEqual(fn(2, 0, -1, 4, BILL), -20)

    def test_strict_and_inclusive(self):
        fn = Accelerator(verify=True).tiered_sum
        for a,b,d in ((-5, 80, 7), (-1, 1, 3), (0, -3, 7), (7, -16, 1), (1, 0, 2)):
            for var in ("x", "y"):
                for rel in OPS:
                    for coeffs in ((0, 0, 0), (0, -2, -1), (0, 3, 9), (1, -4, 4),
                                   (1, -3, 2), (2, -7, 1), (-1, -2, 8), (H, 0, 1-H)):
                        expr = ("if", var, rel, *coeffs, ("*", "x", "y"), ("-", "x", 7))
                        job = (39, a, b, d, expr)
                        self.assertEqual(fn(*job), simple(*job))

    def test_both_sides_change(self):
        rand = Random(361145)
        for _ in range(320):
            def branch():
                field = rand.choice(("x", "y"))
                u = rand.randint(-3, 3)
                v = rand.randint(-14, 14)
                w = rand.randint(-100, 100)
                return ("if", field, rand.choice(tuple(OPS)), u, v, w,
                        rand.choice(("x","y",0,17)), ("-", rand.choice(("x","y")), 3))
            tree = ("*", ("-", branch(), branch()), ("*", branch(), branch()))
            job = (rand.randint(0, 182), rand.randint(-17,17), rand.randint(-250,250),
                   rand.randint(1, 17), tree)
            self.assertEqual(tiered_sum(*job), simple(*job))

    def test_huge_schedules(self):
        fn = Accelerator(verify=True).tiered_sum
        # Exactly two positions have a rounded value equal to the midpoint.
        half = ("if", "y", "==", 0, 1, -N//4, ("*", "x", "y"), 0)
        self.assertEqual(fn(N, 1, 0, 2, half), (N+1)*(N//4))
        # No multiple of five is equal to either root.
        skip = ("if", "y", "==", 1, -3, 2, 0, 1)
        self.assertEqual(fn(N, 5, 0, 1, skip), N)
        flat = ("if", "y", "<", 1, 0, -2, ("*", "x", "x"), 0)
        self.assertEqual(fn(N, 0, -1, 2, flat), (N-1)*N*(2*N-1)//6)
        cube = ("*", ("*", "y", "y"), "y")
        exceptions = ("if", "y", "==", 1, 4, 3, 0, cube)
        self.assertEqual(fn(N, -1, 0, 1, exceptions), -(N*(N-1)//2)**2 + 28)

    def test_endpoint_line_and_last_exception(self):
        fn = Accelerator(verify=True).tiered_sum
        last = ("if", "x", "==", 0, 1, -(N-1), "y", 0)
        self.assertEqual(fn(N, 1-N, 0, N, last), -(N-1))
        self.assertEqual(fn(N, 1-N, 1, N, last), -(N-2))
        y3 = ("*", "y", ("*", "y", "y"))
        for a,b,d in ((-N, -N, 1), (N, N, N-1), (-295764416920441, 1, 478544560574293)):
            tree = ("+", last, ("if", "x", ">", -1, N, 0, y3, 1))
            end = (a*(N-1)+b)//d
            self.assertEqual(fn(N,a,b,d,tree)-fn(N-1,a,b,d,tree), end**3+end)

    def test_size_and_degree(self):
        tree = 1
        for _ in range(17):
            tree = ("+", tree, 1)
        self.assertEqual(tiered_sum(4, 1, 0, 1, tree), 72)
        one_too_deep = ("+", tree, 0)
        t = ("+", 1, 1)
        for _ in range(4):
            t = ("+", t, t)
        for _ in range(8):
            t = ("+", t, 1)
        self.assertEqual(tiered_sum(1, 0, 0, 1, t), 40)
        for invalid in (one_too_deep, ("+", t, 1),
                        ("*", ("*", "x", "y"), ("*", "x", "y")),
                        ("if", "x", ">", 0, 0, 1, 1, ("*", "y", ("*", "x", ("*", "x", "x"))))):
            with self.assertRaises(ValueError):
                tiered_sum(0, 1, 0, 1, invalid)

    def test_invalid_inputs_and_inactive_paths(self):
        class T(tuple):
            pass

        class I(int):
            pass

        class S(str):
            pass

        for field, cases in enumerate(((N+1,-1,True), (N+1,-N-1,False), (N+1,-N-1,I(1)), (0,N+1,True))):
            for value in cases:
                args = [0,0,0,1,BILL]
                args[field] = value
                with self.assertRaises((TypeError,ValueError)):
                    tiered_sum(*args)
        invalid = (True, 0.5, None, "z", I(7), T(BILL), S("x"), 10001, -10001, (),
                   ("+",1), ("+",1,2,3), (S("*"),1,2), ("%",1,2), ["+",1,2],
                   ("if","x","<",0,0,0,1), ("if","y","<",H+1,0,0,1,2),
                   ("if","t","<",0,0,0,1,2), ("if","x","=",0,0,0,1,2),
                   ("if","x",S("<"),0,0,0,1,2), ("if","x","<",True,0,0,1,2))
        for bad in invalid:
            for fn in (tiered_sum, Accelerator(verify=True).tiered_sum, Accelerator(strategy="direct").tiered_sum):
                with self.assertRaises((TypeError,ValueError)):
                    fn(0, 0, 0, 1, ("if", "x", "==", 0, 0, 0, 0, bad))


if __name__ == "__main__":
    unittest.main()
