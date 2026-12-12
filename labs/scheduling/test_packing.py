"""Independent first-fit differential checks on small and adversarial jobs."""
from fractions import Fraction
from itertools import product
import unittest

if __package__:
    from .packing import Caps, Item, pack, validate
else:
    from packing import Caps, Item, pack, validate


def reference(jobs, caps):
    """Sort by exact rational priority and rescan every prior bin from scratch."""
    def priority(job):
        return max(Fraction(job.work, caps.work), Fraction(job.size, caps.size))

    result = []
    for lane in dict.fromkeys(job.lane for job in jobs):
        group = (job for job in jobs if job.lane == lane)
        bins = []
        for job in sorted(group, key=priority, reverse=True):
            for batch in bins:
                if (len(batch) < caps.count
                        and job.work + sum(x.work for x in batch) <= caps.work
                        and job.size + sum(x.size for x in batch) <= caps.size):
                    batch.append(job)
                    break
            else:
                bins.append([job])
        result.extend(bins)
    return result


class PackingTests(unittest.TestCase):
    def compare(self, jobs, caps):
        expected = reference(jobs, caps)
        for method in ("sweep", "scan", "auto", "best", "next", "balanced"):
            batches = pack(iter(jobs), caps, method=method)
            validate(iter(jobs), caps, map(iter, batches))
            if method in ("sweep", "scan", "auto"):
                self.assertEqual(batches, expected, (method, caps, jobs))
            if method == "balanced":
                self.assertLessEqual(len(batches), len(expected))

    def test_bulk_and_stripes(self):
        for runs in (15, 16, 17):
            jobs = [Item(10*r+i, 90-r, 1+r) for r in range(runs) for i in range(9)]
            self.compare(jobs, Caps(200, 99, 4))
        for d in (2, 3, 5, 8):
            count, m = 2*d*d, d*(d-1)
            u = (d+1)*count
            rows = [(u, 1)]*m + [(1, u-1)]*m + [(d+1, d+1)]*(d*count-2*m)
            jobs = [Item(i, *row) for i, row in enumerate(rows)]
            caps = Caps(d*u, d*u, count)
            self.compare(jobs, caps)
            self.assertEqual(len(pack(jobs, caps)), 3*d-2)
            # The count bound alone forces at least d batches.
            self.assertEqual(pack(jobs, caps, method="balanced"), [jobs[i::d] for i in range(d)])

    def test_multilane_stripes(self):
        caps = Caps(11, 13, 3)
        # Count, work and size respectively force 3, 2 and 3 batches.
        jobs = [Item(lane+str(i), w, s, lane) for i in range(7)
                for lane, n, w, s in (("z", 7, 1, 1), ("x", 4, 5, 1), ("y", 5, 1, 6)) if i < n]
        expected = []
        for lane, k in zip("zxy", (3, 2, 3)):
            group = [j for j in jobs if j.lane == lane]
            expected.extend(group[i::k] for i in range(k))
        self.compare(jobs, caps)
        self.assertEqual(pack(jobs, caps, method="balanced"), expected)
        # Only the last lane needs fallback. Two jobs together exceed work.
        extra = [Item(i, 6, 2, "a") for i in range(3)]
        self.compare(jobs+extra, caps)
        self.assertEqual(pack(jobs+extra, caps, method="balanced"), expected+[[j] for j in extra])

    def test_all_tiny_inputs(self):
        # 1,555 + 1,885 = 3,440 ordered inputs, including repeated weights.
        for w, s, n in ((2, 3, 4), (3, 4, 3)):
            weights = list(product(range(1, w+1), range(1, s+1)))
            for length in range(n+1):
                for rows in product(weights, repeat=length):
                    self.compare([Item(i, *row) for i, row in enumerate(rows)], Caps(w, s, 2))

    def test_stale_residual_and_reentry(self):
        # Bin zero's waiting work drops from 4 to 2 via a size-led placement.
        # Its stale 4 must be ignored, then the live 2 must beat bin one.
        for weights in ([(6, 1), (2, 6), (4, 1), (2, 1)],
                        [(7, 3), (1, 7), (2, 1), (1, 1)]):
            for count in (2, 4):
                for sign in (-1, 1):
                    jobs = [Item(i, *row[::sign]) for i, row in enumerate(weights)]
                    self.compare(jobs, Caps(10, 10, count))

    def test_lanes_ties_and_scalar(self):
        # Equal ratios across dimensions, mixed ID types, interleaved lanes
        # and groups on both sides of the small-input crossover.
        weights = [(160, 32), (16, 320), (64, 128), (96, 96), (48, 192)]
        for n in (95, 96, 97, 127, 128, 129, 257):
            jobs = [Item(i if lane else str(i), *weights[(7*i+bool(lane)) % len(weights)], lane)
                    for i in range(n) for lane in ("z", "")]
            self.compare(jobs, Caps(512, 1024, 5))
        for n in (1, 3, 99):
            for w, s in ((100, 10000), (10000, 100)):
                self.compare([Item(i, i % 29 + 1, i % 31 + 1) for i in range(173)],
                             Caps(w, s, n))
        huge = 2**70
        self.compare([Item(1, huge, 1), Item(2, 1, huge+1), Item(3, huge, 1)],
                     Caps(2*huge, 2*huge, 5))
        # 32,896 failed probes for a direct scan, no full bins to skip.
        self.compare([Item(i, 501, 1) for i in range(257)], Caps(1000, 1000, 300))

    def test_auto_chunks_masks_and_fallback(self):
        jobs = [Item(i, 1+i%5, 1+3*i%8) for i in range(199)]
        self.compare(jobs, Caps(35, 56, 7))  # Only count can bind.
        jobs = [Item(i, 1+17*i%67, 1+29*i%61) for i in range(281)]
        self.compare(jobs, Caps(101, 97, 5))  # Two distinct mask thresholds.
        # More than 32 million logical bits at 4,001 distinct weights per
        # dimension. The leading job fills a bin, then every two small jobs fit.
        n = 4001
        caps = Caps(4*n, 4*n, 2)
        small = [Item(i, i+1, n-i) for i in range(n-1)]
        full = Item(n, 4*n, 4*n)
        order = sorted(small, key=lambda j: max(j.work, j.size), reverse=True)
        expected = [[full]] + [order[i:i+2] for i in range(0, n-1, 2)]
        for method in ("auto", "scan", "sweep"):
            self.assertEqual(pack(small+[full], caps, method=method), expected)

    def test_bad_inputs_and_batches(self):
        caps = Caps(5, 5, 2)
        a, b, c = [Item(i, 1, 1) for i in (1, 2, 3)]
        for axis, invalid in product(range(3), (0, -1, False, True, 1.0, None)):
            fields = [5, 5, 2]
            fields[axis] = invalid
            bad = Caps(*fields)
            self.assertRaises(ValueError, pack, [], bad)
            self.assertRaises(ValueError, validate, [], bad, [])
        for invalid in (False, True):
            self.assertRaises(ValueError, pack, [Item(invalid, 1, 1)], caps)
        self.assertRaises(ValueError, pack, [a], caps, method="unknown")
        for bad in (a, Item(True, 1, 1), Item("", 1, 1), Item(2, 1, 1, None),
                    Item(2, 0, 1), Item(2, 6, 1), Item(2, 1, 6), Item(2, 1, 1.0)):
            self.assertRaises(ValueError, pack, [a, bad], caps)
        for altered in (b, Item(True, 1, 1), Item(1, True, 1), Item(1, 1, 1.0),
                        Item(1, 2, 1), Item(1, 1, 2), Item(1, 1, 1, "other")):
            self.assertRaises(ValueError, validate, [a], caps, [[altered]])
        for batches in ([], [[]], [[a], []], [[a], [a]]):
            self.assertRaises(ValueError, validate, [a], caps, batches)
        for group in ([a, b, c], [a, Item(2, 5, 1)], [a, Item(2, 1, 5)],
                      [a, Item(2, 1, 1, "other")]):
            self.assertRaises(ValueError, validate, group, caps, [group])


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(PackingTests)
    if not unittest.TextTestRunner().run(suite).wasSuccessful():
        raise AssertionError("packing tests failed")


if __name__ == "__main__":
    run()
