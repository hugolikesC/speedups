"""Check independent sorting and filtering on every small slice and random large ones."""
import itertools
import random
import statistics
import unittest

from speedups import RangeIndex


class Indexable:
    def __init__(self, n):
        self.n = n

    def __index__(self):
        return self.n


class RangeTests(unittest.TestCase):
    def test_every_small_slice(self):
        for n in range(6):
            for data in itertools.product((-13, 7, 211), repeat=n):
                tree = RangeIndex(iter(data))
                self.assertEqual(len(tree), n)
                self.assertEqual(tree.distinct, len(set(data)))
                for i in range(n + 1):
                    for j in range(i, n + 1):
                        ordered = sorted(data[i:j])
                        actual = [tree.kth(i, j, k) for k in range(j - i)]
                        self.assertEqual(ordered, actual)
                        if ordered:
                            self.assertEqual(tree.median_low(i, j), statistics.median_low(ordered))
                        for x in (-50, -13, -12, 7, 8, 211, 300):
                            self.assertEqual(tree.count_less(i, j, x), sum(v < x for v in ordered))
                            self.assertEqual(tree.count(i, j, x, x + 1), ordered.count(x))

    def test_words_and_irregular_alphabets(self):
        rand = random.Random(771492)
        for n in (63, 64, 65, 127, 128, 129, 1151, 8192):
            for alphabet in (1, 2, 3, 8, 9, 257, 1024):
                data = [rand.randrange(alphabet) - 32 for _ in range(n)]
                tree = RangeIndex(data)
                for iteration in range(96):
                    i, j = sorted(rand.sample(range(n + 1), 2))
                    if iteration == 0:
                        i, j = 0, n
                    k = rand.randrange(j - i)
                    low, high = rand.randrange(-50, 275), rand.randrange(-50, 275)
                    self.assertEqual(tree.kth(i, j, k), sorted(data[i:j])[k])
                    self.assertEqual(tree.count_less(i, j, high), sum(x < high for x in data[i:j]))
                    self.assertEqual(tree.count(i, j, low, high),
                                     sum(low <= x < high for x in data[i:j]))

    def test_large_signed_and_snapshot(self):
        huge = 1 << 1500
        data = [huge, -huge, 0, 1, -huge, huge]
        tree = RangeIndex(data)
        data.clear()
        self.assertEqual(tree.kth(0, 6, 5), huge)
        self.assertEqual(tree.median_low(0, 6), 0)
        self.assertEqual(tree.count(0, 6, -huge, huge), 4)
        self.assertEqual(tree.count_less(0, 6, -huge), 0)
        self.assertGreater(tree.routing_bytes, 0)

    def test_empty_single_and_all_equal(self):
        for data in ([], [7], [0] * 512):
            tree = RangeIndex(data)
            self.assertEqual(tree.routing_bytes, 0)
            self.assertEqual(tree.count_less(0, len(tree), 99), len(tree))
            self.assertEqual(tree.count(0, 0, 0, 1), 0)
            with self.assertRaises(IndexError):
                tree.median_low(0, 0)
            if data:
                self.assertEqual(tree.kth(0, len(tree), 0), data[0])

    def test_bounds(self):
        tree = RangeIndex([1, 2, 3])
        for a, b in ((-1, 0), (0, 4), (2, 1), (1, -3)):
            for method, tail in ((tree.kth, (0,)), (tree.median_low, ()),
                                 (tree.count, (1, 5)), (tree.count_less, (3,))):
                with self.assertRaises(IndexError):
                    method(a, b, *tail)
        for k in (-1, 2):
            with self.assertRaises(IndexError):
                tree.kth(0, 2, k)
        for job in (lambda: RangeIndex([3.0]), lambda: tree.kth(0, 3, 2.0),
                    lambda: tree.count(0, 3, 1.0, 2), lambda: tree.count_less(0.5, 2, 1)):
            with self.assertRaises(TypeError):
                job()

    def test_index_protocol(self):
        tree = RangeIndex(map(Indexable, [10, 3, 2, 9]))
        self.assertEqual(tree.kth(Indexable(0), Indexable(2), Indexable(1)), 10)
        self.assertEqual(tree.count_less(0, 4, Indexable(9)), 2)
        self.assertEqual(tree.count(0, 4, Indexable(3), Indexable(10)), 2)


if __name__ == "__main__":
    unittest.main()
