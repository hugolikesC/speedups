"""Compare matching bounds with exact packing on small independent cases."""

from itertools import combinations_with_replacement
from random import Random
import unittest

if __package__:
    from . import matching_bound, oracle
    from .packing import Caps, Item
else:
    import matching_bound
    import oracle
    from packing import Caps, Item


def items(rows, lane=""):
    return [Item(f"{lane}-{i}", w, s, lane) for i, (w, s) in enumerate(rows)]


class MatchingBoundTests(unittest.TestCase):
    def check_case(self, rows, limits):
        jobs = items(rows)
        bound = matching_bound.lower_bound(iter(jobs), Caps(*limits))
        self.assertGreaterEqual(bound, oracle.lower_bound(rows, limits))
        optimum = oracle.optimal_count(rows, limits)
        self.assertLessEqual(bound, optimum)
        if limits[2] <= 2:
            self.assertEqual(bound, optimum)
        self.assertEqual(matching_bound.lower_bound(reversed(jobs), Caps(*limits)), bound)

    def test_small_multisets(self):
        alphabet = [(1, 1), (1, 4), (2, 3), (3, 2), (4, 1)]
        for n in range(7):
            for rows in combinations_with_replacement(alphabet, n):
                for limits in ((5, 5, 2), (6, 5, 4)):
                    with self.subTest(rows=rows, limits=limits):
                        self.check_case(rows, limits)

    def test_random_asymmetric(self):
        rng = Random(6862)
        for _ in range(180):
            w, s = rng.randint(3, 20), rng.randint(3, 30)
            rows = [(rng.randint(1, w), rng.randint(1, s))
                    for _ in range(rng.randint(3, 10))]
            limits = (w, s, rng.randint(1, 6))
            with self.subTest(rows=rows, limits=limits):
                self.check_case(rows, limits)

    def test_matching_improves_bound_even_with_triple(self):
        rows = [(8, 2), (7, 9), (4, 4), (2, 7), (1, 5), (9, 8),
                (4, 9), (9, 7), (9, 3), (1, 2)]
        # The triple (8,2), (1,5), (1,2) fits in one bin.
        limits = (10, 10, 4)
        self.assertEqual(oracle.lower_bound(rows, limits), 6)
        self.assertEqual(matching_bound.lower_bound(items(rows), Caps(*limits)), 7)
        self.assertEqual(oracle.optimal_count(rows, limits), 7)

    def test_separate_lanes_and_exact_pairs(self):
        rows = [(4, 6), (8, 1), (6, 4), (8, 7), (2, 7), (2, 5), (2, 6)]
        caps = Caps(10, 10, 4)
        first = items(rows, "first")
        second = items([(1, 1)] * 5, "second")
        self.assertEqual(matching_bound.lower_bound(first, caps), 5)
        self.assertEqual(matching_bound.lower_bound(first + second, caps), 7)
        self.assertEqual(matching_bound.lower_bound(first + second, Caps(10, 10, 1)), 12)
        self.assertEqual(matching_bound.lower_bound([], caps), 0)

    def test_shared_validation(self):
        for jobs, caps in (
            ([Item(1, 1, 2, "a"), Item(1, 1, 2, "b")], Caps(2, 2, 1)),
            ([Item(1, 1, 3)], Caps(2, 2, 2)),
            ([Item(1, True, 1)], Caps(2, 2, 2)),
            ([], Caps(1, 1, 0)),
        ):
            with self.assertRaises(ValueError):
                matching_bound.lower_bound(jobs, caps)


if __name__ == "__main__":
    unittest.main()
