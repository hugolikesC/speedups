import itertools
from random import Random
import unittest

from speedups.accelerator import Accelerator
from speedups.walk import walk


def direct(nxt, cost, start, count):
    total = 0
    for _ in range(count):
        total += cost[start]
        start = nxt[start]
    return start, total


class WalkTests(unittest.TestCase):
    def test_departure_order_and_wraps(self):
        nxt = (1, 2, 1, 2)
        cost = (7, -2, 5, 1)
        queries = ((0, 0), (0, 1), (0, 2), (0, 3), (0, 7), (3, 2), (0, 1))
        expected = ((0, 0), (1, 7), (2, 5), (1, 10), (1, 16), (1, 6), (1, 7))
        self.assertEqual(Accelerator(verify=True).walk(nxt, cost, queries), expected)
        self.assertEqual(walk(nxt, cost, queries), expected)
        self.assertEqual(walk(nxt, cost, ()), ())

    def test_all_graphs_through_four_states(self):
        for n in range(1, 5):
            queries = tuple(itertools.product(range(n), (0, 1, 2, 3, 4, 8, 9, 12, 27, 41)))
            cost = (1, -7, 22, 0)[:n]
            for nxt in itertools.product(range(n), repeat=n):
                expected = tuple(direct(nxt, cost, *q) for q in queries)
                self.assertEqual(walk(nxt, cost, queries), expected)
                self.assertEqual(walk(nxt, cost, queries[-1:]), expected[-1:])

    def test_precision_and_new_costs(self):
        h = 10**15
        q = ((0, h), (1, h), (0, h))
        engine = Accelerator(verify=True)
        for a in (10**6, -10**6, 0):
            self.assertEqual(engine.walk((0, 0), (a, -a), q),
                             ((0, h*a), (0, (h-2)*a), (0, h*a)))
            self.assertEqual(engine.walk((0,), (a,), ((0, h),)), ((0, h*a),))

    def test_overlapping_and_disjoint_paths(self):
        rng = Random(2431087)
        ref = Accelerator(strategy="direct")
        for n in (5, 16, 25, 37, 200, 1053):
            for m in (1, 2, 7, n, n+1):
                nxt = tuple(rng.randrange(n) for _ in range(n))
                c = tuple(rng.randint(-10**6, 10**6) for _ in range(n))
                q = tuple((rng.randrange(n), rng.choice((8, 9, 11, n//m, n//m+1,
                          rng.randrange(10**15), 10**15))) for _ in range(m))
                self.assertEqual(walk(nxt, c, q), ref.walk(nxt, c, q))

    def test_many_successively_deeper_merges(self):
        n = 8193
        nxt = (0,) + tuple(range(n-1))
        cost = tuple(range(n))
        q = tuple((i, 10**15 if i % 3 == 0 else 9 + i//3) for i in range(n))
        def answer(i, t):
            end = max(i-t, 0)
            return end, (i-end)*(i+end+1)//2
        self.assertEqual(walk(nxt, cost, q), tuple(answer(i, t) for i, t in q))

    def test_strict_arguments(self):
        class Derived(int):
            pass

        for engine in (Accelerator(), Accelerator(strategy="direct"), Accelerator(verify=True)):
            for nxt, cost, queries in (
                ((), (), ()), ([0], (0,), ()), ((0,), [1], ()), ((0,), (), ()),
                ((1,), (0,), ()), ((-1,), (0,), ()), ((False,), (1,), ()),
                ((0,), (True,), ()), ((0,), (10**6+1,), ()), ((0,), (-10**6-1,), ()),
                ((0,), (Derived(0),), ()), ((0,), (0,), []), ((0,), (0,), ([],)),
                ((0,), (0,), ((0,),)), ((0,), (0,), ((-1, 2),)), ((0,), (0,), ((1, 2),)),
                ((0,), (0,), ((False, 1),)), ((0,), (0,), ((0, True),)),
                ((0,), (0,), ((0, 1.0),)), ((0,), (0,), ((0, -1),)),
                ((0,), (0,), ((0, 10**15+1),)), ((0,)*200001, (0,)*200001, ()),
                ((0,), (0,), ((0, 0),)*200001)
            ):
                with self.assertRaises(ValueError):
                    engine.walk(nxt, cost, queries)


if __name__ == "__main__":
    unittest.main()
