"""Constructive checks for the two-resource first-fit guarantees."""

import unittest

if __package__:
    from .packing import Caps, Item, pack, validate
else:
    from packing import Caps, Item, pack, validate


SHARP = [(5, 2), (4, 3), (1, 5), (3, 1), (4, 2), (3, 7), (4, 1), (1, 5), (5, 4)]
ORDER = [[6, 1], [3, 8], [9, 2], [5, 7], [4]]


def direct(jobs, caps):
    """Place jobs in the supplied order without sorting or an index."""
    bins = []
    for job in jobs:
        for batch in bins:
            if (job.lane == batch[0].lane and len(batch) < caps.count
                    and job.work + sum(x.work for x in batch) <= caps.work
                    and job.size + sum(x.size for x in batch) <= caps.size):
                batch.append(job)
                break
        else:
            bins.append([job])
    return bins


class GuaranteeTests(unittest.TestCase):
    def confirm(self, jobs, caps, witness, expected):
        # The displayed feasible packing meets the elementary count bound.
        validate(jobs, caps, witness)
        self.assertEqual(len(witness), (len(jobs) + caps.count - 1) // caps.count)
        for method in ("scan", "sweep", "auto"):
            actual = pack(iter(jobs), caps, method=method)
            validate(jobs, caps, actual)
            self.assertEqual([[j.id for j in b] for b in actual], expected)

    def test_distinct_priorities(self):
        jobs = [Item(i, *row) for i, row in
                enumerate([(8, 1), (1, 7), (1, 5), (1, 4), (2, 3)])]
        witness = [[jobs[0], jobs[2], jobs[3]], [jobs[1], jobs[4]]]
        self.confirm(jobs, Caps(10, 10, 3), witness, [[0, 1], [2, 3], [4]])

    def test_sharp_count_three(self):
        jobs = [Item(i, *p) for i, p in enumerate(SHARP, 1)]
        witness = [jobs[i:i+3] for i in range(0, 9, 3)]
        self.confirm(jobs, Caps(10, 10, 3), witness, ORDER)

    def test_separate_ceilings(self):
        jobs = [Item(i+9*r, *p, lane=str(r))
                for r in (0, 1) for i, p in enumerate(SHARP, 1)]
        witness = [jobs[i:i+3] for i in range(0, 18, 3)]
        expected = ORDER + [[i+9 for i in b] for b in ORDER]
        self.confirm(jobs, Caps(10, 10, 3), witness, expected)
        self.assertGreater(len(expected), (3*len(witness)+1)//2)

    def test_unsorted(self):
        jobs = [Item(i, x, x) for i, x in enumerate((2, 2, 7, 7))]
        for c in (2, 3, 4):
            caps = Caps(10, 10, c)
            self.assertEqual(len(direct(jobs, caps)), 3)
            pairs = pack(jobs, caps)
            validate(jobs, caps, pairs)
            self.assertEqual(len(pairs), 2)

    def test_asymptotic_family(self):
        for d in range(2, 10):
            count, p = 2*d*d, d+1
            weight = count*p
            caps = Caps(d*weight, d*weight, count)
            u = d*(d-1)
            v = count-2*d+2
            a = [Item(i, weight, 1) for i in range(u)]
            b = [Item(i+u, 1, weight-1) for i in range(u)]
            f = [Item(i+2*u, p, p) for i in range(d*v)]
            witness = [a[i*(d-1):(i+1)*(d-1)] + b[i*(d-1):(i+1)*(d-1)]
                       + f[i*v:(i+1)*v] for i in range(d)]
            expected = [[j.id for j in group[t:t+width]]
                        for group, width in ((a, d), (b, d), (f, count))
                        for t in range(0, len(group), width)]
            self.assertEqual((len(witness), len(expected), len(expected[-1])),
                             (d, 3*d-2, 2*d))
            # Reverse the type order to exercise the priority sort.
            self.confirm(f+b+a, caps, witness, expected)


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(GuaranteeTests)
    if not unittest.TextTestRunner().run(suite).wasSuccessful():
        raise AssertionError("guarantee checks failed")


if __name__ == "__main__":
    run()
