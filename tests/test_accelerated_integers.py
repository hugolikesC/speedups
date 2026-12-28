"""Public integer program tests on Python and optional CPython backends."""
from itertools import product
from operator import neg
import os
from pathlib import Path
import random
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest

from speedups.accelerator import Accelerator


def score(x, read):
    left = read("left")
    return x + read("east" if (left + x) & 1 else "west")


def post(value):
    return (value // 3) * 2


def fresh(fn, transform, fields, items, k):
    if fields is None:
        values = tuple(transform(fn(x)) for x in items)
    else:
        values = tuple(transform(fn(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


class Contract:
    def test_call_counts_on_a_branch_change(self):
        op = self.make(strategy="reuse").integers(
            score, post, {"left": 0, "east": 2, "west": 1})
        items = (2, 3, 3, 2)
        self.assertEqual(op(items), (2, 2, 2, 2))
        self.assertEqual(op.stats, (4, 2, 2, "reuse"))
        self.assertEqual(op(items), (2, 2, 2, 2))
        self.assertEqual(op.stats, (4, 0, 0, "replay"))
        self.assertEqual(op(items, {"west": 3}), (2, 2, 2, 2))
        self.assertEqual(op.stats, (4, 1, 0, "reuse"))
        self.assertEqual(op(items, {"left": 1}), (2, 4, 4, 2))
        self.assertEqual(op.stats, (4, 2, 2, "reuse"))
        op.clear()
        self.assertEqual(op.stats, (0, 0, 0, "empty"))
        self.assertEqual(op(items), (2, 4, 4, 2))
        op.reset()
        self.assertEqual(op(items), (2, 2, 2, 2))

    def test_rollback_and_invalid_reads(self):
        for verify in (False, True):
            engine = self.make(verify=verify)
            initial = {"n": 2}
            store = []

            def fn(i, read):
                store.append(read)
                if i == 4:
                    try:
                        read("missing")
                    except KeyError:
                        return 0
                if i == 5:
                    raise ArithmeticError
                if i == 6:
                    raise StopIteration
                if i == 7:
                    return True
                if i == 8:
                    return op((0,))
                if i == 9:
                    op.clear()
                value = read(field_name="n")
                return i * value

            op = engine.integers(fn, abs, initial, k=1)
            initial["n"] = -1
            self.assertEqual(op((1, 3)), (1,))
            for i, error in ((4, RuntimeError), (5, ArithmeticError), (6, RuntimeError),
                             (7, TypeError), (8, RuntimeError), (9, RuntimeError)):
                before = op.stats
                with self.assertRaises(error):
                    op((1, i), {"n": 0})
                self.assertEqual(before, op.stats)
                self.assertEqual(op((1, 3)), (1,))
            for reader in store:
                with self.assertRaises(RuntimeError):
                    reader("n")

    def test_argument_binding_is_distinct_from_a_failed_field_read(self):
        def f(item, read):
            try:
                read()
            except TypeError:
                return item
            raise AssertionError("missing argument accepted")
        op = self.make(verify=True).integers(f, abs, {})
        self.assertEqual(op((-1,)), (1,))

    def test_validation_even_before_replay(self):
        engine = self.make()
        for bad in ([], {1: 4}, {"n": True}, {"n": 2.0}):
            with self.assertRaises(TypeError):
                engine.integers(score, post, bad)
        for k in (0, -1, 1 << 100):
            with self.assertRaises(ValueError):
                engine.integers(abs, post, k=k)
        with self.assertRaises(ValueError):
            engine.integers(score, post, {"": 1})
        with self.assertRaises(TypeError):
            engine.integers(0, post)
        with self.assertRaises(TypeError):
            engine.integers(neg, post, k=True)
        p = engine.integers(neg, post)
        p((1, 2))
        for items in ([1, 2], (True, 2), (1.0, 2), (1, "x")):
            with self.assertRaises(TypeError):
                p(items)
        with self.assertRaises(KeyError):
            p((1,), {"x": 4})
        with self.assertRaises(TypeError):
            p((1,), ())
        with self.assertRaises(TypeError):
            engine.integers(neg, lambda x: False)((-1,))
        with self.assertRaises(ValueError):
            engine.integers(neg, post, k=1)(())

    def test_cannot_counterfeit_integer_types_with_class_equality(self):
        class NumericMeta(type):
            def __hash__(cls):
                return hash(int)

            def __eq__(cls, other):
                return other is int

        class Record(metaclass=NumericMeta):
            pass

        fake = Record()
        for strategy in ("auto", "reuse", "direct"):
            engine = self.make(strategy=strategy)
            for fn, items in (
                (engine.integers(lambda i: 1, int), (1, fake)),
                (engine.integers(lambda i: 1 if i else fake, lambda x: 1), (1, 0)),
                (engine.map(lambda i: 1 if i else fake).top(1), (1, 0)),
            ):
                with self.assertRaises(TypeError):
                    fn(items)
            if strategy != "direct":
                with self.assertRaises(TypeError):
                    engine.map(lambda _: 0)((1, fake))

    def test_backoff_recovers_after_turnover(self):
        for with_fields in (False, True):
            fields = {"left": 1, "east": 6, "west": -9} if with_fields else None
            fn = score if with_fields else abs
            auto = self.make(capacity=512).integers(fn, neg, fields, k=7)
            forced = self.make(capacity=512, strategy="reuse").integers(fn, neg, fields, k=7)
            observed = []
            for n in range(7):
                xs = tuple(range(160*n, 160*(n + 1)))
                result = auto(xs)
                self.assertEqual(result, forced(xs))
                self.assertEqual(result, fresh(fn, neg, fields, xs, 7))
                observed.append(auto.stats.strategy)
                self.assertEqual(forced.stats.strategy, "reuse")
            self.assertIn("direct", observed[1:])
            self.assertIn("reuse", observed[2:])
            hot = (10, 5, 0, 10) * 64
            self.assertEqual(auto(hot), forced(hot))
            self.assertLessEqual(auto.stats.evaluations, 3)
            self.assertEqual(auto(hot), forced(hot))
            self.assertEqual(auto.stats.evaluations, 0)

    def test_mixed(self):
        rng = random.Random(199715)
        huge = 2**190
        for mode, cap, watched, k in product(("auto", "reuse", "direct"), (0, 1, 9, 512),
                                              (False, True), (None, 1, 4)):
            start = {"left": 1, "east": 4, "west": 5} if watched else None
            fields = None if start is None else start.copy()
            fn = score if watched else abs
            op = self.make(capacity=cap, strategy=mode).integers(fn, post, start, k)
            old = []
            for frame in range(21):
                n = rng.choice((0 if k is None else k, 16, 128))
                items = tuple(rng.randint(-4, 8) * rng.choice((1, 1, 1, huge)) for _ in range(n))
                changes = {}
                if watched:
                    changes = {key: rng.randint(-11, 11) for key in fields if rng.randrange(3) == 0}
                    fields.update(changes)
                before = (repr(items), repr(changes))
                result = op(items, changes)
                self.assertEqual(before, (repr(items), repr(changes)))
                expected = fresh(fn, post, fields, items, k)
                self.assertEqual(result, expected)
                self.assertTrue(all(type(x) is int for x in result))
                old.append((result, expected))
                if not cap or mode == "direct":
                    self.assertEqual(op.stats, (n, n, n, "direct"))
                if frame % 8 == 5:
                    op.clear()
            for result, expected in old:
                self.assertEqual(result, expected)


class Portable(Contract, unittest.TestCase):
    make = Accelerator

    def test_detect_failure_even_when_program_has_committed(self):
        offset = iter((1, 2, 3, 3))
        op = Accelerator(verify=True).integers(lambda i, read: next(offset) * read("x"),
                                               abs, {"x": 9})
        with self.assertRaises(AssertionError):
            op((0,), {"x": -1})
        self.assertEqual(op((0,)), (27,))
        self.assertEqual(op.backend, "python")


@unittest.skipUnless(os.environ.get("SPEEDUPS_BUILD_FASTPROGRAM") == "1"
                     and sys.implementation.name == "cpython" and sys.platform in ("darwin", "linux")
                     and not sysconfig.get_config_var("Py_GIL_DISABLED"), "explicit local build")
class Native(Contract, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from speedups.fastprogram import build
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.binary = build(Path(temp.name) / "integer engine")

    def make(self, **config):
        return Accelerator.from_native(program_path=self.binary, **config)

    def test_partial_load(self):
        engine = self.make(verify=True)
        op = engine.integers(abs, neg)
        self.assertEqual(op.backend, "native")
        self.assertEqual(op((2, 4, -4)), (-2, -4, -4))
        self.assertEqual(engine.bounds("test", "tests"), (4, 4, 4, 5))


if __name__ == "__main__":
    unittest.main()
