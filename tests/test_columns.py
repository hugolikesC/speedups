"""Behavioral checks for the declarative column API."""

from itertools import product
from operator import itemgetter
import sys
import unittest
from unittest.mock import patch

from speedups import columns
from speedups.accelerator import Accelerator


class ColumnTests(unittest.TestCase):
    def methods(self):
        return (columns.rank_columns, Accelerator().rank_columns,
                Accelerator(verify=True).rank_columns, Accelerator(strategy="direct").rank_columns)

    def test_unchanged_references_and_all_mixed_key_combinations(self):
        first, second = (3, "z", []), (3, "z", [])
        self.assertIsNot(first, second)
        rows = (first, (4, "a", []), second, (1, "c", []), (3, "a", []), first)
        sorted_rows = tuple(sorted(rows, key=itemgetter(0, 1)))
        for fn in self.methods():
            for a, b in product((0, itemgetter(0)), (1, itemgetter(1))):
                for k in (0, 1, 2, 3, 4, 5, 6, 7, None, 10**100):
                    got = fn(rows=rows, primary=a, secondary=b, limit=k)
                    self.assertIs(type(got), tuple)
                    self.assertEqual(list(map(id, got)), list(map(id, sorted_rows[:k])))

    def test_tie_includes_every_observation(self):
        rows = ((8, "m"), (8, "a"), (0, "v"), (6, "p"), (8, "A"), (9, "b"))
        for fn in (columns.rank_columns, Accelerator().rank_columns):
            seen = []

            def lower(row):
                seen.append(row)
                return row[1].casefold()

            out = fn(rows, 0, lower, limit=3)
            self.assertEqual(set(seen), {rows[0], rows[1], rows[4]})
            self.assertEqual(len(seen), 3)
            self.assertIs(out[-1], rows[1])

    def test_dispatch_and_identity_verification(self):
        rows = ((7, 1, []), (6, 2, []))
        invalid = tuple(tuple(list(r)) for r in rows[::-1])
        with patch.object(columns, "rank_columns", return_value=invalid):
            with self.assertRaises(AssertionError):
                Accelerator(verify=True).rank_columns(rows, 0, 1)
            self.assertIs(Accelerator(strategy="direct").rank_columns(rows, 0, 1)[0], rows[1])

    def test_dispatch_native(self):
        rows = ((4, 1), (2, 3))
        with (patch("speedups.first._Bundled.__init__", return_value=None),
              patch.object(columns, "rank_columns_bundled", return_value=rows[::-1]) as native):
            out = Accelerator.from_bundled(verify=True).rank_columns(rows, 0, 1)
            self.assertEqual(out, rows[::-1])
            native.assert_called_once_with(rows, 0, 1, None)
        with patch.dict(sys.modules, {"speedups._frontier": None}):
            with self.assertRaisesRegex(ImportError, "matching native"):
                columns.rank_columns_bundled(rows, 0, 1)

    def test_no_key_needed(self):
        def fail(_):
            self.fail("key not needed")
        for fn in self.methods():
            self.assertEqual(fn((), fail, fail), ())
            self.assertEqual(fn(((1,),), fail, fail), ((1,),))
            self.assertEqual(fn(((1,), (2,)), fail, fail, 0), ())
        self.assertEqual(columns.rank_columns(((2,), (1,)), 0, 99), ((1,), (2,)))

    def test_no_projection_requirement_for_callbacks(self):
        data = ([3, 4], [1, 2])
        self.assertEqual(columns.rank_columns(data, itemgetter(0), itemgetter(1)), data[::-1])

    def test_bad_sources_and_limit(self):
        class SubInt(int):
            pass

        rows = ((4, 1), (3, 2))
        for fn in self.methods():
            for bad in (False, True, 0.0, "title", None, SubInt(1)):
                with self.assertRaises(TypeError):
                    fn(rows, bad, 1, 0)
                with self.assertRaises(TypeError):
                    fn(rows, 0, bad, None)
                if bad is not None:
                    with self.assertRaises(TypeError):
                        fn(rows, 0, 1, bad)
            for neg in (-1, -(10**100)):
                with self.assertRaises(ValueError):
                    fn(rows, neg, 1)
                with self.assertRaises(ValueError):
                    fn(rows, 0, neg)
                with self.assertRaises(ValueError):
                    fn(rows, 0, 1, neg)
            with self.assertRaises(IndexError):
                fn(rows, 10**100, 0)
            with self.assertRaises(TypeError):
                fn(([1], [2]), 0, 0)
            with self.assertRaises(TypeError):
                fn(list(rows), 0, 1)

    def test_key_exceptions_have_original_identity(self):
        class Problem(ValueError):
            pass
        problem = Problem()

        def broken(row):
            raise problem

        for fn in self.methods():
            with self.assertRaises(Problem) as caught:
                fn(((1,), (1,)), 0, broken, limit=1)
            self.assertIs(caught.exception, problem)


if __name__ == "__main__":
    unittest.main()
