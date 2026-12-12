"""Independent interval sweeps and setup-transition regression tests."""
from collections import defaultdict
from itertools import combinations_with_replacement
from random import Random
import unittest

if __package__:
    from .transfer import METHODS, Columns, RankBlocks, Utilization, WindowPlan
else:
    from transfer import METHODS, Columns, RankBlocks, Utilization, WindowPlan


def oracle(rows, a, b):
    """Clip each original pair, then integrate signed endpoint changes."""
    count = total = covered = peak = active = 0
    delta = defaultdict(int)
    for s, e in rows:
        l, r = max(s, a), min(e, b)
        if l < r:
            count += 1
            total += r - l
            delta[l] += 1
            delta[r] -= 1
    previous = a
    for t in sorted(delta):
        if active:
            covered += t - previous
        active += delta[t]
        peak = max(peak, active)
        previous = t
    return Utilization(count, total, covered, peak)


class Checks(unittest.TestCase):
    def compare(self, rows, windows):
        expected = [oracle(rows, *w) for w in windows]
        for name, ctor in METHODS.items():
            plan = ctor(rows)
            actual = [plan.query(*w) for w in windows]
            self.assertTrue(all(type(v) is Utilization for v in actual), name)
            self.assertEqual(actual, expected, name)

    def test_all_small_multisets(self):
        pairs = list(combinations_with_replacement((-2, 0, 1, 3), 2))
        windows = list(combinations_with_replacement((-3, -2, 0, 1, 3, 4), 2))
        for n in range(4):
            for rows in combinations_with_replacement(pairs, n):
                self.compare(rows, windows)

    def test_uneven_ties_and_fragments(self):
        rng = Random(23982)
        for n in (31, 32, 33, 63, 64, 65, 134, 383):
            rows = [(rng.randrange(-60, 11), rng.randrange(11, 50)) for _ in range(n)]
            windows = [(-61, 12), (9, 51), (0, 25)]
            self.compare(rows, windows)
            rows = [(a, a + rng.randrange(60)) for a in
                    (rng.randrange(-n, n) for _ in range(n))]
            rows += rows[:7]
            windows = [tuple(sorted((rng.randint(-n, n), rng.randint(-n, n))))
                       for _ in range(36)]
            self.compare(rows, windows)
            big = 10**90
            self.compare([(a-big, b-big) for a, b in rows],
                         [(a-big, b-big) for a, b in windows])

    def test_later_peak_and_partial_block(self):
        # A later complete block already establishes a peak larger than
        # the number of ranks available in the leading fragment.
        rows = [(0, 1), (1, 10)] + [(2, 10)] * 62
        self.compare(rows, [(0, 10), (1, 2), (1, 3), (2, 10)])

    def test_purchases_and_exact_edges(self):
        rows = tuple((100*i, 100*i + 70) for i in range(512))
        for commit in (True, False):
            for compact in (True, False):
                plan = WindowPlan(iter(rows), block=64, commit=commit, compact=compact)
                for j in range(120):
                    q = 8000 + j, 13220 + j
                    self.assertEqual(plan.query(*q), oracle(rows, *q))
                self.assertEqual(plan.built_rows(), 128)
                for q in [(6370, 19200), (6369, 19200), (6370, 19201), (19100, 19170)]:
                    self.assertEqual(plan.query(*q), oracle(rows, *q))
                for j in range(24):
                    q = j, 51200 - j
                    self.assertEqual(plan.query(*q), oracle(rows, *q))
                self.assertEqual(plan.built_rows(), 640)
                gates = list(plan.gates.values())
                if plan.wide is not None:
                    gates.append(plan.wide)
                for gate in gates:
                    self.assertLessEqual(gate.costs.online, 2 * gate.costs.optimum)
                with self.assertRaises(ValueError):
                    plan.query(9, 8)

    def test_short_visits_and_region_switch(self):
        rows = tuple((100*i, 100*i + 70) for i in range(1100))
        windows = [(j, 6300+j) for j in (0, 1, 70000, 2, 3, 4, 5)]
        windows.append((-1, 110000))
        expected = [oracle(rows, *q) for q in windows]
        for method, counts in (
            ("first", [512, 512, 1024, 1024, 1024, 1024, 1024, 2124]),
            ("repeat", [0, 0, 0, 0, 0, 512, 512, 1612]),
            ("transfer", [0] * len(windows)),
        ):
            plan = METHODS[method](rows)
            for q, answer, count in zip(windows, expected, counts):
                self.assertEqual(plan.query(*q), answer, (method, q))
                self.assertEqual(plan.built_rows(), count, (method, q))

    def test_input_contract(self):
        class Time:
            def __index__(self):
                return 3
        for cls in (Columns, WindowPlan):
            self.assertEqual(cls([(Time(), 8)]).query(0, Time()), Utilization(0, 0, 0, 0))
            with self.assertRaises(ValueError):
                cls([(3, 2)])
            with self.assertRaises(TypeError):
                cls([(1.2, 2)])
            with self.assertRaises(ValueError):
                cls([]).query(3, 2)
        with self.assertRaises(ValueError):
            WindowPlan([], block=-2)
        self.assertEqual(RankBlocks(Columns([])).query(0, 1), Utilization(0, 0, 0, 0))


if __name__ == "__main__":
    unittest.main()
