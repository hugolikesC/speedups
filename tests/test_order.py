"""Behavior of the first-call two-key sort and its integration points."""
import itertools
from random import Random
import sys
import unittest
from unittest.mock import patch

from speedups import order
from speedups.accelerator import Accelerator


class TestRankOnce(unittest.TestCase):
    def test_empty_and_singleton_skip_both_keys(self):
        def fail(_):
            self.fail("unnecessary key")

        for fn in (order.rank_once, Accelerator().rank_once,
                   Accelerator(verify=True).rank_once, Accelerator(strategy="direct").rank_once):
            row = {}
            self.assertEqual(fn((), fail, fail), ())
            self.assertIs(fn((row,), fail, fail)[0], row)
            self.assertEqual(fn((row, row), fail, fail, 0), ())
            self.assertEqual(fn((row,), fail, fail, 0), ())

    def test_keyword_and_identity(self):
        a, b, c, d = [0], [0], [0], [0]
        mapping = {id(a): (1, 10), id(b): (1, 10), id(c): (0, 2), id(d): (2, 0)}
        rows = (b, a, c, b, d)
        for fn in (order.rank_once, Accelerator(verify=True).rank_once):
            got = fn(rows=rows, primary=lambda r: mapping[id(r)][0],
                     secondary=lambda r: mapping[id(r)][1], limit=4)
            self.assertIs(type(got), tuple)
            self.assertEqual(list(map(id, got)), list(map(id, (c, b, a, b))))

    def test_every_cutoff(self):
        for keys in itertools.product(range(3), repeat=5):
            rows = tuple([i, k, 2-i % 3] for i, k in enumerate(keys))
            for k in (0, 1, 2, 3, 4, 5, 6, None, 10**100):
                self.compare(rows, k)

    def compare(self, rows, k):
        expected = sorted(rows, key=lambda row: (row[1], row[2]))[:k]
        primary, secondary = [], []

        def p(row):
            primary.append(row[0])
            return row[1]

        def s(row):
            secondary.append(row[0])
            return row[2]

        out = order.rank_once(rows, p, s, k)
        seen = {r[1] for r in expected}
        counts = {}
        for _, key, _ in rows:
            counts[key] = counts.get(key, 0) + 1
        self.assertIs(type(out), tuple)
        self.assertEqual(list(map(id, out)), list(map(id, expected)))
        self.assertCountEqual(primary, [r[0] for r in rows] if k != 0 and len(rows) > 1 else [])
        self.assertCountEqual(secondary, [i for i, key, _ in rows if key in seen and counts[key] > 1])

    def test_limit_edges_and_shifting_boundary(self):
        rng = Random(370123)
        for n in (16, 63, 64, 65, 255, 256, 257, 4096):
            for scale in (1, 7, 64, n, 2*n):
                rows = tuple((i, rng.randrange(scale), rng.randrange(13)) for i in range(n))
                for k in (1, 2, n//4, n//4+1, 63, 64, 65, n-1, n+1, 10**100):
                    self.compare(rows, k)
        rows = tuple((i, (600 - i)//3, -i) for i in range(600))
        self.compare(rows, 64)

    def test_key_domains(self):
        for keys in ((0, -1, 2**500, -(2**500), 2**63, 0, -1, -2),
                     ("", "\0", "a", "á", "\ud800", "b", "b", "a"),
                     (b"", b"\x00\xff", b"b", b"aa", b"a", b"b", b"x", b"\xff")):
            rows = tuple((i, key, chr(65 + 7 - i)) for i, key in enumerate(keys))
            for k in (1, 2, 4, None):
                self.compare(rows, k)

    def test_exceptions(self):
        class ExampleError(Exception):
            pass

        def fail(_):
            raise ExampleError("caller")

        for fn in (order.rank_once, Accelerator().rank_once):
            for k in (1, None):
                for a, b in ((fail, abs), (abs, fail)):
                    with self.assertRaisesRegex(ExampleError, "caller"):
                        fn((2, -2, 4, 5, 6), a, b, k)
                self.assertEqual(fn((2, -2, 4, 5, 6), abs, int, k), (-2, 2, 4, 5, 6)[:k])

    def test_invalid(self):
        for fn in (order.rank_once, Accelerator().rank_once, Accelerator(strategy="direct").rank_once):
            for args in (([], abs, abs), ((), 1, abs), ((), abs, 1), ((), abs, abs, True),
                         ((), abs, abs, 1.0), ((), abs, abs, "1")):
                with self.assertRaises(TypeError):
                    fn(*args)
            for limit in (-1, -10**100):
                with self.assertRaises(ValueError):
                    fn((), abs, abs, limit)

    def test_direct_and_verification(self):
        rows = ((1,), (0,), (2,))
        direct = Accelerator(strategy="direct")
        with patch.object(order, "rank_once", return_value=rows):
            self.assertEqual(direct.rank_once(rows, min, max), tuple(sorted(rows)))
            with self.assertRaises(AssertionError):
                Accelerator(verify=True).rank_once(rows, min, max)
        with patch.object(order, "rank_once", return_value=tuple(tuple(list(r)) for r in sorted(rows))):
            with self.assertRaises(AssertionError):
                Accelerator(verify=True).rank_once(rows, min, max)

    def test_bundled_is_explicit(self):
        rows = ((1,), (0,))
        with (patch("speedups.first._Bundled.__init__", return_value=None),
              patch.object(order, "rank_bundled", return_value=rows[::-1]) as f):
            self.assertEqual(Accelerator.from_bundled().rank_once(rows, min, max), rows[::-1])
            f.assert_called_once_with(rows, min, max, None)
        with patch.dict(sys.modules, {"speedups._rankbuckets": None}):
            with self.assertRaisesRegex(ImportError, "matching native"):
                order.rank_bundled(rows, min, max)


if __name__ == "__main__":
    unittest.main()
