"""Cross-check the no-triple certificate by enumerating actual triples."""

from itertools import combinations, combinations_with_replacement
from random import Random
import unittest

if __package__:
    from .triples import _frontier, no_triple
else:
    from triples import _frontier, no_triple


def brute(rows, limits):
    work, size, count = limits
    return count < 3 or all(
        sum(w for w, s in group) > work or sum(s for w, s in group) > size
        for group in combinations(rows, 3)
    )


class TripleTests(unittest.TestCase):
    def check_case(self, rows, limits):
        truth = brute(rows, limits)
        kept = _frontier(rows, limits[1])
        self.assertEqual(brute(kept, limits), truth)
        for parts in (1, 2, 4):
            answer = no_triple(iter(rows), iter(limits), parts=parts)
            self.assertFalse(answer and not truth)
            if parts >= len(kept) - 2:
                self.assertEqual(answer, truth)
        self.assertEqual(no_triple(reversed(rows), limits, parts=len(rows) + 1), truth)

    def test_small_multisets(self):
        alphabet = [(1, 1), (1, 3), (2, 2), (3, 1), (2, 4), (4, 2)]
        for n in range(7):
            for rows in combinations_with_replacement(alphabet, n):
                for limits in ((5, 6, 3), (8, 5, 8)):
                    with self.subTest(rows=rows, limits=limits):
                        self.check_case(rows, limits)

    def test_random_traces(self):
        rng = Random(948239)
        for _ in range(250):
            work, size = rng.randint(3, 30), rng.randint(3, 30)
            rows = [(rng.randint(1, work), rng.randint(1, size))
                    for _ in range(rng.randint(3, 15))]
            limits = (work, size, rng.randint(2, 10))
            with self.subTest(rows=rows, limits=limits):
                self.check_case(rows, limits)

    def test_ties_count_and_boundaries(self):
        rows = [(1, 2)] * 500 + [(1, 1)] * 3
        self.assertEqual(_frontier(rows, 3), [(1, 1)] * 3)
        self.assertFalse(no_triple(rows, (3, 3, 3)))
        self.assertTrue(no_triple(rows, (3, 3, 2)))
        self.assertTrue(no_triple(rows, (3, 2, 3)))
        k = 10**100
        rows = [(k, 3 * k), (2 * k, 2 * k), (3 * k, k)]
        self.check_case(rows, (6 * k, 6 * k, 3))
        self.check_case(rows, (6 * k - 1, 6 * k, 3))

    def test_rank_refinement(self):
        # Three independent projections onto work, size and their sum all
        # allow a triple. A rank split certifies that no triple can fit.
        rows = [(5, 6), (3, 4), (1, 9), (6, 2), (2, 5), (2, 7),
                (2, 4), (2, 5), (8, 1)]
        self.assertTrue(brute(rows, (10, 10, 3)))
        self.assertFalse(no_triple(rows, (10, 10, 3), parts=1))
        self.assertTrue(no_triple(rows, (10, 10, 3)))

    def test_default_can_be_inconclusive(self):
        rows = [(x, 46 - x) for x in (9, 3, 9, 45, 38, 28, 29, 4, 12, 39, 31, 2)]
        limits = (67, 71, 3)
        self.assertTrue(brute(rows, limits))
        self.assertFalse(no_triple(rows, limits))
        self.assertTrue(no_triple(rows, limits, parts=len(rows)))

    def test_validation(self):
        for bad in (None, 0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                no_triple([], (1, 2, 3), parts=bad)
        for bad in (None, (), (1, 2), (1, 2, 0), (3, 4, 1.0), (1, True, 2)):
            with self.assertRaises(ValueError):
                no_triple([], bad)
        for bad in (None, [(1,)], [(0, 1)], [(True, 1)], [(1.0, 1)], [(1, 4)]):
            with self.assertRaises(ValueError):
                no_triple(bad, (3, 3, 1))


if __name__ == "__main__":
    unittest.main()
