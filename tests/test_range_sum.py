import unittest
from math import comb
from random import Random

from speedups.accelerator import Accelerator
from speedups.range_sum import range_sum


class RangeSumTests(unittest.TestCase):
    def test_window_lengths(self):
        source = "sum((i - j + 1) * price + pause for i in range(n) for j in range(i + 1))"
        for n in (0, 1, 2, 8, 10**12, 10**15):
            params = dict(price=6, pause=3, n=n)
            expected = 6 * comb(n + 2, 3) + 3 * comb(n + 1, 2)
            self.assertEqual(range_sum(source, params), expected)
            for mode in ("direct", "auto", "reuse"):
                self.assertEqual(Accelerator(strategy=mode, verify=True).range_sum(source, params), expected)

    def test_small_domains(self):
        rng = Random(71419)
        engine = Accelerator(verify=True)
        source = ("sum((i+k-j)*(-3 + q*i) + r*(k*j - i*i) for i in range(n) "
                  "for j in range(a*i + c) for k in range(d + b*i + j))")
        for _ in range(200):
            n, a, b, c, d = (rng.randrange(6) for _ in range(5))
            q, r = rng.randint(-40, 40), rng.randint(-40, 40)
            expected = sum((i+k-j)*(-3 + q*i) + r*(k*j - i*i) for i in range(n)
                           for j in range(a*i+c) for k in range(d+b*i+j))
            params = dict(n=n, a=a, b=b, c=c, d=d, q=q, r=r)
            self.assertEqual(engine.range_sum(source, params), expected)

    def test_empty_and_rectangular(self):
        engine = Accelerator(verify=True)
        for n in (0, 1, 2, 3, 100, 10**15):
            self.assertEqual(engine.range_sum("sum(3 for i in range(n) for j in range(0))", {"n": n}), 0)
            self.assertEqual(engine.range_sum("sum(i for i in range(1) for j in range(i))", {}), 0)
            src = "sum(i*j + j - i for i in range(n) for j in range(n))"
            self.assertEqual(engine.range_sum(src, {"n": n}), comb(n, 2)**2)
            src = "sum(1 for i in range(n) for j in range(i) for k in range(j) for l in range(k) for m in range(l))"
            self.assertEqual(engine.range_sum(src, {"n": n}), comb(n, 5))

    def test_max_degrees(self):
        engine = Accelerator(verify=True)
        for power in range(10):
            body = "*".join(["i"] * power) or "1"
            src = f"sum({body} for i in range(n))"
            for n in (0, 1, 31):
                self.assertEqual(engine.range_sum(src, {"n": n}), sum(i ** power for i in range(n)))
            self.assertIs(type(engine.range_sum(src, {"n": 10**15})), int)
        for offset in (0, 1, 2, 3, 10**15):
            for power in range(9):
                body = "*".join(["j"] * power) or "1"
                for factor in (0, 1, 3, 8):
                    src = f"sum({body} for i in range(n) for j in range(m*i+c))"
                    engine.range_sum(src, dict(n=10**12, m=factor, c=offset))

    def test_reject_source(self):
        for source in (
            "", " ", "sum(1)", "sum(x for x in range(2)) # note", "sum(\n1 for x in range(1))",
            "sum(True for x in range(1))", "sum(1.0 for x in range(2))", "sum(x for x in range(-1))",
            "sum(1 for i in range(1,3))", "sum(x for x in range(1) if x)", "sum(n for x in range(n))",
            "sum(x for x in range(x))", "sum(x for x in range(y) for y in range(2))",
            "sum(x for x in range(2) for x in range(2))", "sum(x for x,y in range(3))",
            "sum(x**2 for x in range(3))", "sum(1/x for x in range(2))", "sum(-x for x in range(2))",
            "sum(1 for i in range(2) for j in range(i*i))", "sum(x for x in range(1) for j in range(9*x))",
            "sum(1 for i in range(2) for j in range(8*i+i))", "sum(2 for x in range(1000000000000001))",
            "sum(2 for x in range(1000000000000000+1))", "sum(2 for x in range(1) for y in range(x-1))",
            "sum(1000001 for i in range(1))", "sum(x for x in range(4) for y in other(2))",
            "sum(1 for range in range(3))", "sum(1 for _x in range(3))", "sum(1 for é in range(1))",
            "sum(i.real for i in range(2))", "sum(abs(i) for i in range(2))", "sum(i for i in range(n=1))",
            "sum(1 for a in range(1) for b in range(1) for c in range(1) for d in range(1) "
            "for e in range(1) for f in range(1))",
            "sum("+"*".join(["i"]*10)+" for i in range(2))",
            "sum("+"+".join(["i"]*25)+" for i in range(2))",
            "sum(1 for i in range("+"+".join(["1"]*26)+"))",
            "sum("+"+".join(["("+"+".join(["i"]*8)+")"]*5)+" for i in range(2))",
            "sum(i for i in range(2))"+" "*1024,
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                range_sum(source, {})

    def test_reject_params(self):
        class NotInt(int):
            pass
        class NotDict(dict):
            pass
        source = "sum(i for i in range(n))"
        for bad in (-1, True, 10**15 + 1, 1.0, NotInt(3), None):
            with self.assertRaises(ValueError):
                range_sum(source, {"n": bad})
        for obj in ({"n": 2, "m": 3}, {"n": 3, "i": 3}, {1: 3}, {"sum": 3},
                    {"n": 3, "": 1}, {"n": 1, "_": 3}, {str(i): i for i in range(65)}):
            with self.assertRaises(ValueError):
                range_sum(source, obj)
        for a, b in ((source, NotDict(n=2)), (source, None), (None, {})):
            with self.assertRaises(TypeError):
                range_sum(a, b)
        with self.assertRaises(ValueError):
            range_sum("sum(n for i in range(2))", {"n": 10**6+1})


if __name__ == "__main__":
    unittest.main()
