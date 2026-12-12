"""Check the packing oracle against an independent subset partitioner."""

from itertools import combinations_with_replacement
from random import Random
import unittest

if __package__:
    from .oracle import MAX_EXACT_JOBS, lower_bound, optimal_count
else:
    from oracle import MAX_EXACT_JOBS, lower_bound, optimal_count


def partition_count(rows, limits):
    """Minimize over all feasible subsets containing the first remaining job."""
    work, size, count = limits
    end = 1 << len(rows)
    fits = [False] * end
    best = [0] * end
    for mask in range(1, end):
        chosen = [job for i, job in enumerate(rows) if mask & (1 << i)]
        fits[mask] = (len(chosen) <= count and
                      sum(w for w, s in chosen) <= work and
                      sum(s for w, s in chosen) <= size)
        first = mask & -mask
        best[mask] = len(chosen)
        part = mask
        while part:
            if part & first and fits[part]:
                best[mask] = min(best[mask], 1 + best[mask ^ part])
            part = (part - 1) & mask
    return best[-1]


class OracleTests(unittest.TestCase):
    def check_instance(self, rows, limits):
        work, size, count = limits
        basic = max((sum(w for w, s in rows) + work - 1) // work,
                    (sum(s for w, s in rows) + size - 1) // size,
                    (len(rows) + count - 1) // count)
        expected = partition_count(rows, limits)
        bound = lower_bound(iter(rows), iter(limits))
        self.assertLessEqual(basic, bound)
        self.assertLessEqual(bound, expected)
        self.assertEqual(optimal_count(reversed(rows), limits), expected)

    def test_exhaustive_multisets(self):
        alphabet = [(1, 1), (1, 3), (3, 1), (2, 2), (3, 3)]
        for n in range(7):
            for rows in combinations_with_replacement(alphabet, n):
                for limits in ((4, 4, 2), (5, 4, 3)):
                    with self.subTest(rows=rows, limits=limits):
                        self.check_instance(rows, limits)

    def test_seeded_asymmetric_cases(self):
        rng = Random(10103)
        for _ in range(160):
            w, s = rng.randint(1, 20), rng.randint(1, 30)
            limits = (w, s, rng.randint(1, 8))
            rows = [(rng.randint(1, w), rng.randint(1, s))
                    for _ in range(rng.randint(1, 8))]
            with self.subTest(rows=rows, limits=limits):
                self.check_instance(rows, limits)

    def test_stronger_than_totals(self):
        # Four pairwise incompatible jobs, even across the two groups.
        rows = [(8, 2)] * 2 + [(3, 6)] * 2
        self.assertEqual(lower_bound(rows, (10, 10, 4)), 4)
        # The 5-unit job leaves room for only one companion, losing a slot.
        rows = [(5, 1)] + [(1, 1)] * 5
        self.assertEqual(lower_bound(rows, (6, 10, 3)), 3)
        # No more than two of the seven 4-unit jobs fit together.
        rows = [(4, 1)] * 7 + [(1, 1)]
        self.assertEqual(lower_bound(rows, (10, 10, 10)), 4)

    def test_equal_thresholds_and_large_integers(self):
        # One job enters a clique at the same threshold as the other leaves.
        for scale in (1, 10**100 + 7):
            rows = [(2 * scale, 8), (8 * scale, 2)]
            self.check_instance(rows, (10 * scale, 10, 2))
            rows[0] = (2 * scale + 1, 8)
            self.check_instance(rows, (10 * scale, 10, 2))

    def test_feasible_and_infeasible_search_branches(self):
        # First fit in the search ordering uses four bins. Three suffice.
        rows = [(6, 1), (5, 4), (2, 4), (4, 5), (8, 7), (1, 4), (2, 1)]
        self.assertEqual(optimal_count(rows, (10, 10, 6)), 3)
        self.check_instance(rows, (10, 10, 6))
        # The lower bound is strict. No placement in four bins works.
        rows = [(4, 6), (8, 1), (6, 4), (8, 7), (2, 7), (2, 5), (2, 6)]
        self.assertEqual(lower_bound(rows, (10, 10, 4)), 4)
        self.assertEqual(optimal_count(rows, (10, 10, 4)), 5)
        self.check_instance(rows, (10, 10, 4))

    def test_limits_and_guard(self):
        limits = (10, 10, 4)
        self.assertEqual(optimal_count([(1, 1)] * MAX_EXACT_JOBS, limits), 5)
        with self.assertRaises(ValueError):
            optimal_count([(1, 1)] * (MAX_EXACT_JOBS + 1), limits)
        self.assertEqual(lower_bound(((1, 1) for _ in range(10001)), limits), 2501)
        self.assertEqual(optimal_count([], limits), 0)
        self.assertEqual(lower_bound([], limits), 0)

    def test_invalid_input(self):
        for fn in (lower_bound, optimal_count):
            for limits in (None, (), (1, 2), (1, 2, 3, 4), (1, 2, 0),
                           (1, False, 1), (1.0, 1, 1), (1, 2, -1)):
                with self.assertRaises(ValueError):
                    fn([], limits)
            for rows in (None, [1], [(1,)], [(1, 2, 3)], [(1, 0)], [(-1, 2)],
                         [(True, 1)], [(1, 2.0)], [(1, 11)], [(11, 1)]):
                with self.assertRaises(ValueError):
                    fn(rows, (10, 10, 4))


if __name__ == "__main__":
    unittest.main()
