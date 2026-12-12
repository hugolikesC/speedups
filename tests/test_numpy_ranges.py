"""Check accelerated construction and selection against ordinary Python."""
import random
import unittest

from speedups import RangeIndex

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipUnless(np is not None and hasattr(np, "bitwise_count"), "optional NumPy 2+")
class ArrayTests(unittest.TestCase):
    def test_compatible_construction(self):
        gen = random.Random(91027)
        for size in (0, 1, 2, 3, 63, 64, 65, 127, 128, 129, 256, 257, 1024, 2049, 65536, 65537):
            data = list(range(size))
            gen.shuffle(data)
            arr = np.array(data, dtype=">i8")
            tree = RangeIndex.from_numpy(arr)
            self.assertEqual(tree.distinct, size)
            self.assertEqual(len(tree), size)
            other = RangeIndex(data)
            self.assertEqual(tree._layers, other._layers)
            arr[:] = -8
            if size:
                self.assertEqual(tree.kth(0, size, size - 1), size - 1)

    def test_batches(self):
        gen = random.Random(81147)
        for values, dtype in (([0, 1], np.bool_), ([-1000, 5, 17, 0, 6], np.int16),
                              ([2**64 - 1, 2**63, 2**58 + 1], np.uint64),
                              ([-2**63, 2**63 - 1, 1, 1, 2], np.int64),
                              ([1], np.uint32)):
            arr = np.array(gen.choices(values, k=2048), dtype=dtype)[::-2]
            data = list(map(int, arr))
            windows = []
            for _ in range(1129):
                i, j = sorted(gen.sample(range(len(data) + 1), 2))
                windows.append((i, j, gen.randrange(j - i)))
            windows.extend([(0, len(data), 0), (0, len(data), len(data) - 1)])
            expected = [sorted(data[i:j])[k] for i, j, k in windows]
            for tree in (RangeIndex(data), RangeIndex.from_numpy(arr)):
                for kind in (np.int16, np.uint64, np.int32):
                    q = np.array(windows, dtype=kind)
                    old = q.copy()
                    self.assertEqual(tree.kth_numpy(q), expected)
                    self.assertTrue(np.array_equal(q, old))
                self.assertEqual(tree.kth_numpy(np.zeros((0, 3), dtype=np.int32)), [])

    def test_mixed_and_grouped_routes(self):
        rng = random.Random(1313)
        for n in (2047, 2048, 8192):
            original = [i % 71 for i in range(n)]
            for data in (original, sorted(original), [rng.randrange(2**61) for _ in range(n)]):
                tree = RangeIndex.from_numpy(np.array(data, dtype=np.int64))
                self.assertEqual(tree._layers, RangeIndex(data)._layers)
                rows = [(0, n, i) for i in range(17)]
                for size in (1, 16, 17):
                    query = np.array(rows[:size], dtype=np.uint64)
                    self.assertEqual(tree.kth_numpy(query), sorted(data)[:size])
                    with self.assertRaises(IndexError):
                        query[-1, 2] = n
                        tree.kth_numpy(query)

    def test_unbounded_scalar_values(self):
        tree = RangeIndex([-10**100, 0, 10**200, 2])
        self.assertEqual(tree.kth_numpy(np.array([[0, 4, 3]])), [10**200])

    def test_rejections(self):
        tree = RangeIndex([5, 10, 15])
        for bad in ([], np.zeros((2, 2)), np.array([1.0]), np.ma.array([1], mask=[True])):
            with self.assertRaises(TypeError):
                RangeIndex.from_numpy(bad)
        for bad in ([], np.array([1]), np.zeros((2, 3)), np.ones((2, 2), dtype=int),
                    np.ma.array([[0, 1, 0]], mask=[[0, 0, 1]])):
            with self.assertRaises(TypeError):
                tree.kth_numpy(bad)
        for bad in ((0, 0, 0), (-1, 1, 0), (0, 4, 0), (0, 3, 3),
                    (3, 1, 1), (1, 3, -1), (0, 2**64 - 1, 0)):
            with self.assertRaises(IndexError):
                tree.kth_numpy(np.array([bad], dtype=np.uint64 if max(bad) > 2**63 else np.int64))


if __name__ == "__main__":
    unittest.main()
