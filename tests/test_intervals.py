"""Independent unit-tick and coordinate-compression references for time windows."""
import itertools
import random
import unittest
from speedups import IntervalIndex, Utilization
from speedups.intervals import _Peaks


def ticks(rows, a, b):
    bins = [sum(x <= t < y for x, y in rows) for t in range(a, b)]
    return (sum(max(x, a) < min(y, b) for x, y in rows), sum(bins),
            sum(d > 0 for d in bins), max(bins, default=0))


def clipped(rows, a, b):
    fragments = [(max(x, a), min(y, b)) for x, y in rows if max(x, a) < min(y, b)]
    edges = sorted({t for row in fragments for t in row})
    lengths = [r - l for l, r in zip(edges, edges[1:])]
    depth = [sum(l <= t < r for l, r in fragments) for t in edges[:-1]]
    return (len(fragments), sum(y - x for x, y in fragments),
            sum(n for n, d in zip(lengths, depth) if d), max(depth, default=0))


class IntervalTests(unittest.TestCase):
    def test_exhaustive_small(self):
        endpoints = range(-1, 3)
        intervals = list(itertools.combinations_with_replacement(endpoints, 2))
        queries = list(itertools.combinations_with_replacement(range(-2, 4), 2))
        for n in range(4):
            for rows in itertools.combinations_with_replacement(intervals, n):
                tree = IntervalIndex(iter(rows))
                self.assertEqual(len(tree), sum(a < b for a, b in rows))
                for t in range(-2, 4):
                    self.assertEqual(tree.active(t), sum(x <= t < y for x, y in rows))
                for a, b in queries:
                    self.assertEqual(tree.query(a, b), ticks(rows, a, b))

    def test_unbounded_and_negative_times(self):
        scale = 2**190
        rng = random.Random(87923)
        for _ in range(8):
            rows = [tuple(sorted(rng.choices(range(-400, 400), k=2))) for _ in range(60)]
            rows = [(x * scale, y * scale) for x, y in rows]
            tree = IntervalIndex(rows)
            for _ in range(50):
                a, b = sorted((rng.randrange(-500 * scale, 501 * scale),
                               rng.randrange(-500 * scale, 501 * scale)))
                self.assertEqual(tree.query(a, b), clipped(rows, a, b))

    def test_adjacent_and_simultaneous(self):
        rows = [(0, 3), (3, 6), (3, 6), (6, 7), (4, 4)]
        idx = IntervalIndex(rows)
        rows.clear()
        self.assertEqual(idx.query(-2, 10), Utilization(4, 10, 7, 2))
        self.assertEqual(idx.query(3, 6), Utilization(2, 6, 3, 2))
        self.assertEqual(idx.query(6, 6), Utilization(0, 0, 0, 0))
        self.assertEqual(idx.query(2, 4), Utilization(3, 3, 2, 2))
        self.assertEqual([idx.active(x) for x in (0, 3, 6, 7)], [1, 2, 1, 0])
        self.assertEqual(IntervalIndex([(3, 3)]).query(-1, 4), (0, 0, 0, 0))

    def test_peak_blocks(self):
        rng = random.Random(2947)
        for n in (1, 31, 32, 33, 63, 64, 65, 97, 128, 129, 220, 1025, 8193):
            depths = [rng.randrange(10**9) for _ in range(n)]
            peaks = _Peaks(depths)
            for _ in range(512):
                i, j = sorted(rng.choices(range(n), k=2))
                self.assertEqual(peaks.maximum(i, j), max(depths[i:j + 1]))
            self.assertEqual(peaks.maximum(0, n - 1), max(depths))

    def test_validation(self):
        with self.assertRaises(ValueError):
            IntervalIndex([(2, 1)])
        with self.assertRaises(TypeError):
            IntervalIndex([(0, 1.0)])
        idx = IntervalIndex([])
        with self.assertRaises(ValueError):
            idx.query(1, 0)
        with self.assertRaises(TypeError):
            idx.query("-5", 3)
        with self.assertRaises(TypeError):
            idx.active(0.25)


if __name__ == "__main__":
    unittest.main()
