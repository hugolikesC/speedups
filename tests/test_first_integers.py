"""Public first-call behavior with and without a loaded accelerator."""
import os
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest

from speedups.accelerator import Accelerator

ENABLED = (sys.implementation.name == "cpython" and sys.platform in ("darwin", "linux")
           and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1")
           and os.getenv("SPEEDUPS_BUILD_FASTPROGRAM") == "1")


class FirstIntegerTests(unittest.TestCase):
    @staticmethod
    def engine(**options):
        return Accelerator(**options)

    def test_two_arities_with_ranked_ties(self):
        def units(x, read):
            return read("y" if x else "x")

        job = ((("x", 10), ("y", 23)), (
            ((), (0, 1, 0, 1)),
            ((("x", 24),), (0, 1, 0, 1)),
            ((("x", 25), ("y", 25)), (1, 0, 1, 0))))
        post = lambda n: n // 3
        plain = ((), (((), (-3, 3, -4, 2)), ((), (2, 0, -2))))
        for args in ({}, {"verify": True}, {"strategy": "direct"},
                     {"capacity": 1}, {"capacity": 0}, {"strategy": "reuse"}):
            run = self.engine(**args).first_integers
            self.assertEqual(run(units, post, job, k=2), ((1, 3), (0, 2), (0, 1)))
            self.assertEqual(run(units, post, job), ((3, 7, 3, 7), (8, 7, 8, 7), (8, 8, 8, 8)))
            self.assertEqual(run(abs, int, plain, k=2), ((2, 0), (0, 2)))
            self.assertEqual(run(abs, int, ((), ())), ())

    def test_empty_update_and_no_carryover(self):
        run = self.engine().first_integers
        f = lambda item, read: read("cost") + item
        fields = (("cost", 1),)
        frame = ((), (3,) * 12)
        job = (fields, (frame, ((("cost", 6),), ()), frame))
        for _ in range(2):
            self.assertEqual(run(f, int, job), ((4,) * 12, (), (9,) * 12))

    def test_bad_inputs(self):
        run = self.engine().first_integers
        for k, error in ((0, ValueError), (-1, ValueError), (2**100, ValueError),
                         (True, TypeError), (1.5, TypeError)):
            with self.assertRaises(error):
                run(abs, int, ((), ()), k=k)
        for bad in ((), (None, ()), ((), []), ((), (None,)),
                    ((("a", 1.2),), ()), ((("a", 3, 2),), ()), ((), (((), [4]),)),
                    ((), (((), (False,)),)), ((), (({}, ()),))):
            with self.assertRaises(TypeError):
                run(abs, int, bad)
        with self.assertRaises(ValueError):
            run(abs, int, ((("a", 1), ("a", 1)), ()))
        with self.assertRaises(ValueError):
            run(abs, int, ((("a", 1),), (((("a", 1), ("a", 2)), ()),)))
        with self.assertRaises(KeyError):
            run(abs, int, ((), (((("a", 1),), ()),)))
        with self.assertRaises(ValueError):
            run(abs, int, ((), (((), (4,)),)), k=2)

    def test_callback_failure(self):
        run = self.engine().first_integers
        data = ((), (((), (3,) * 16),))
        for error in (StopIteration, KeyError, ArithmeticError):
            def fail(item):
                raise error
            for callbacks in ((fail, int), (int, fail)):
                with self.assertRaises(RuntimeError if error is StopIteration else error):
                    run(*callbacks, data)
                self.assertEqual(run(abs, int, data), ((3,) * 16,))

    def test_verification_detects_disagreement(self):
        # Deliberately impure callback to exercise the independent check.
        seq = iter(range(100))
        with self.assertRaises(AssertionError):
            self.engine(verify=True).first_integers(
                lambda item: next(seq), int, ((), (((), (1,) * 12),)))


@unittest.skipUnless(ENABLED, "optional integer engine")
class FirstNativeAdapterTests(FirstIntegerTests):
    @classmethod
    def setUpClass(cls):
        from speedups.fastprogram import build
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.path = build(directory.name)

    @classmethod
    def engine(cls, **options):
        return Accelerator.from_native(program_path=cls.path, **options)

    def test_old_binary_fallback(self):
        engine = self.engine()
        factory = engine._native.program
        self.assertTrue(callable(factory.first))
        del factory.first
        job = ((), (((), (3, -9)),))
        self.assertEqual(engine.first_integers(abs, int, job), ((3, 9),))


if __name__ == "__main__":
    unittest.main()
