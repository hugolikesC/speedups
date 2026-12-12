"""Compare pair packing and unrestricted certificates with exhaustive partitions."""
from functools import cache
from itertools import combinations, combinations_with_replacement, product
from random import Random
import unittest

if __package__:
    from .packing import Caps, Item, pack, validate
    from .pairing import pairs, solve
else:
    from packing import Caps, Item, pack, validate
    from pairing import pairs, solve


def optimum(jobs, caps):
    """List every legal subset, then cover the first pending job in every way."""
    n = len(jobs)
    blocks = [[] for _ in jobs]
    triple = False
    for k in range(1, min(n, caps.count) + 1):
        for indices in combinations(range(n), k):
            batch = [jobs[i] for i in indices]
            if (len({j.lane for j in batch}) == 1
                    and sum(j.work for j in batch) <= caps.work
                    and sum(j.size for j in batch) <= caps.size):
                blocks[indices[0]].append((k, sum(1 << i for i in indices)))
                triple |= k == 3

    @cache
    def cover(mask, limit):
        if not mask:
            return 0
        first = (mask & -mask).bit_length() - 1
        return 1 + min(cover(mask ^ block, limit) for k, block in blocks[first]
                       if k <= limit and block & mask == block)

    full = (1 << n) - 1
    return cover(full, min(caps.count, 2)), cover(full, caps.count), triple


class PairingTests(unittest.TestCase):
    def compare(self, jobs, caps):
        bounded, unrestricted, triple = optimum(jobs, caps)
        two = Caps(caps.work, caps.size, min(caps.count, 2))
        packed = pairs(iter(jobs), caps)
        validate(jobs, two, packed)
        self.assertEqual(len(packed), bounded, (jobs, caps))
        first = pack(iter(jobs), two, method="sweep")
        validate(jobs, two, first)
        self.assertEqual(len(first), bounded, (jobs, caps))
        more = pack(iter(jobs), caps, method="sweep")
        validate(jobs, caps, more)
        self.assertLessEqual(unrestricted, len(more), (jobs, caps))
        self.assertLessEqual(len(more), bounded, (jobs, caps))
        report = solve(iter(jobs), caps)
        if caps.count <= 2:
            self.assertIsNotNone(report)
        if triple:
            self.assertIsNone(report)
        if report is not None:
            validate(jobs, caps, report)
            self.assertEqual(len(report), unrestricted, (jobs, caps))
        return report

    def test_small_partitions(self):
        # 1,555 ordered inputs and 1,287 five-item multisets.
        for length in range(5):
            for rows in product(list(product(range(1, 4), range(1, 3))), repeat=length):
                self.compare([Item(i, *row) for i, row in enumerate(rows)], Caps(3, 2, 2))
        for rows in combinations_with_replacement(product(range(1, 4), repeat=2), 5):
            self.compare([Item(i, *row) for i, row in enumerate(rows)], Caps(4, 4, 3))

    def test_choice_and_boundaries(self):
        # The first job can take 2 or 3. Taking 2 leaves 3 and 4 incompatible.
        jobs = [Item(1, 7, 2), Item(2, 3, 2), Item(3, 3, 7), Item(4, 6, 4)]
        for cap in (1, 2, 3):
            self.compare(jobs, Caps(10, 10, cap))
        exact = [Item(i, i, 4-i) for i in (1, 2, 3)]
        self.assertIsNone(self.compare(exact, Caps(6, 6, 3)))
        copies = [Item(i, 2**70, 2**70) for i in range(7)]
        self.assertIsNotNone(self.compare(copies, Caps(2**71, 2**71, 7)))

    def test_full_prefix_on_power_of_two(self):
        # Every size fits. The entire tree is one search interval.
        for n in (2, 4, 8, 16):
            jobs = [Item(i, i, 1) for i in range(1, n+1)]
            self.assertEqual(len(self.compare(jobs, Caps(n+1, 2, 2))), n//2)

    def test_positive_certificates(self):
        for rows in ([(4, 1)] * 3, [(1, 4)] * 3,
                     [(4, 4), (2, 5), (5, 2), (3, 4), (4, 3)]):
            jobs = [Item(i, *row) for i, row in enumerate(rows)]
            self.assertIsNotNone(self.compare(jobs, Caps(10, 10, 4)))
        heavy = [Item(i, *row) for i, row in enumerate([(51, 1), (1, 51)] * 2)]
        self.assertIsNotNone(self.compare(heavy, Caps(100, 100, 4)))
        lanes = [Item(i, 1, 1, str(i//2)) for i in range(6)]
        self.assertIsNotNone(self.compare(lanes, Caps(100, 100, 6)))

    def test_limits_of_pair_bound(self):
        # A third dimension would break even the two-job optimum. With
        # capacity 10 per axis, X=(8,2,2), Y=(2,7,2), Z=(1,1,6), P=(3,1,5)
        # give XY, Z, P in priority order, although XZ and YP fit.
        caps = Caps(10, 10, 3)
        jobs = [Item(i, w, 1) for i, w in enumerate((6, 5, 3, 2, 2, 2))]
        self.compare(jobs, caps)
        self.assertEqual((optimum(jobs, caps)[1], len(pack(jobs, caps))), (2, 3))
        jobs = [Item(i, 3, 1) for i in range(3)]
        self.compare(jobs, caps)
        self.assertEqual((len(pack(jobs, caps)), len(pairs(jobs, caps))), (1, 2))

    def test_lanes_and_ties(self):
        rng = Random(3205)
        for n in range(1, 9):
            for count in range(1, 6):
                jobs = [Item(i//2 if i % 2 else str(i//2), rng.randint(1, 6),
                             rng.randint(1, 5), rng.choice(("x", "x", "y"))) for i in range(n)]
                self.compare(jobs, Caps(7, 6, count))


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(PairingTests)
    if not unittest.TextTestRunner().run(suite).wasSuccessful():
        raise AssertionError("pairing tests failed")


if __name__ == "__main__":
    run()
