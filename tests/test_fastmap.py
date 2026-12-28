"""Optional compiled first-batch map equivalence and ownership checks."""
import gc
import os
from random import Random
import sys
import sysconfig
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
import weakref

from speedups import _native_build, fastprogram


ENABLED = (sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
           and sys.platform in ("darwin", "linux")
           and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1")
           and os.environ.get("SPEEDUPS_BUILD_FASTPROGRAM") == "1")
STRESS = os.environ.get("SPEEDUPS_STRESS_FASTPROGRAM") == "1"


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected value operation")


class BadTuple(tuple):
    __len__ = __iter__ = __getitem__ = forbidden


class BadInt(int):
    __eq__ = __hash__ = __int__ = __index__ = forbidden


class BadString(str):
    __eq__ = __hash__ = __len__ = forbidden


class BadBytes(bytes):
    __eq__ = __hash__ = __len__ = forbidden


class Answer:
    __bool__ = __hash__ = __eq__ = __repr__ = forbidden


@unittest.skipUnless(ENABLED, "build with SPEEDUPS_BUILD_FASTPROGRAM=1 on supported CPython")
class MapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        binary = fastprogram.build(directory.name)
        cls.once = staticmethod(_native_build.load(binary, "_fused").map_once)

    def test_arguments_and_empty(self):
        for args in ((), (int,), (None, ()), (str, []), (int, BadTuple((0,))), (abs, (), 3)):
            with self.assertRaises(TypeError):
                self.once(*args)
        self.assertEqual(self.once(forbidden, ()), ())
        self.assertEqual(self.once(abs, (-3,)), (3,))

    def test_duplicate_work_is_job_local(self):
        calls = []

        def fold(label):
            calls.append(label)
            return label.casefold() if label else None

        labels = ("Straße", "first", "", "first") * 3000
        for i in (1, 2):
            self.assertEqual(self.once(fold, labels), ("strasse", "first", None, "first")*3000)
            self.assertEqual(calls, ["Straße", "first", ""] * i)

    def test_direct_without_user_operations(self):
        for item, tail in ((0, False), (1, BadInt(1)), ("x", BadString("x")),
                           (b"x", BadBytes(b"x")), (1, 1.0), (b"a", "a"),
                           ("a", b"a"), (0.0, -0.0), ([], []), (Answer(), Answer())):
            values = (item,) * 6000 + (tail, item)
            calls = []

            def callback(key):
                calls.append(id(key))
                return type(key)

            self.assertEqual(self.once(callback, values), tuple(map(type, values)))
            self.assertEqual(calls, list(map(id, values)))

    def test_arbitrary_results(self):
        answers = (None, False, 0, (), float("nan"), NotImplemented, Ellipsis, frozenset(), Answer())
        for size in (1, 2, 1200):
            items = tuple(range(len(answers))) * size
            got = self.once(answers.__getitem__, items)
            self.assertIs(type(got), tuple)
            self.assertEqual(len(got), len(items))
            self.assertTrue(all(obj is answers[key] for key, obj in zip(items, got)))

    def test_exact_collision_handling(self):
        p = sys.hash_info.modulus
        huge = 1 << 5000
        values = (-1, -2, huge, -huge, 0, p, -p) + tuple(p*i for i in range(30))
        items = (0,) * 64 + values * 200
        self.assertEqual(self.once(lambda x: (x, -x), items), tuple((x, -x) for x in items))

    def test_equal_distinct_values_and_varied_distributions(self):
        for key in ("a\0b\ud800✴️", "x"*55, "商品-55", "é"*175):
            for as_bytes in (False, True):
                def make():
                    return (key.encode("utf-8", "surrogatepass") if as_bytes else (key+"!")[:-1])

                items = tuple(make() for _ in range(8000))
                calls = []

                def callback(value):
                    calls.append(value)
                    return value[::-1]

                self.assertIsNot(items[0], items[1])
                self.assertEqual(self.once(callback, items), (make()[::-1],) * len(items))
                self.assertEqual(calls, [make()])
        sequence = tuple(range(5000)) + (0, 1) * 4096 + tuple(range(10000)) + (9,) * 8192
        calls = []
        self.assertEqual(self.once(calls.append, sequence), (None,) * len(sequence))
        self.assertLess(len(calls), 19000)
        self.assertEqual(self.once(abs, sequence), sequence)

    def test_errors_and_reference_cleanup(self):
        class Halt(StopIteration):
            pass

        for exc in (Halt, StopIteration, LookupError, TypeError, ArithmeticError, KeyboardInterrupt):
            for values in ((-1,), tuple(range(1024)) + (-1,), (1, 2)*6000 + (-1,)):
                refs = []

                def callback(key):
                    if key < 0:
                        raise exc()
                    result = Answer()
                    refs.append(weakref.ref(result))
                    return result

                with self.assertRaises(RuntimeError if issubclass(exc, StopIteration) else exc):
                    self.once(callback, values)
                self.assertTrue(all(ref() is None for ref in refs))
                self.assertEqual(self.once(int, values), values)
        answer = Answer()
        before = sys.getrefcount(answer)
        items = (0,) * 128 + tuple(range(10000)) + (7,) * 4096
        result = self.once(lambda _: answer, items)
        self.assertEqual(sys.getrefcount(answer), before + len(items))
        del result
        self.assertEqual(sys.getrefcount(answer), before)

    def test_readmission_recursion_and_threads(self):
        results = []

        def worker():
            results.append(self.once(abs, (-9,) * 500))

        def callback(key):
            if key == 1:
                thread = Thread(target=worker)
                thread.start()
                thread.join()
            gc.collect()
            return self.once(str, (key,) * 90)

        batch = (1, 2) * 512
        response = self.once(callback, batch)
        self.assertEqual(response, (("1",)*90, ("2",)*90)*512)
        self.assertEqual(results, [(9,)*500])

        def recurse(key):
            return self.once(recurse, (key,))

        previous = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(100)
            with self.assertRaises(RecursionError):
                self.once(recurse, (0,))
        finally:
            sys.setrecursionlimit(previous)

    def test_seeded_boundaries(self):
        rng = Random(9173345)
        widths = [1, 15, 16, 17, 31, 32, 33, 47, 48, 127, 128, 511, 512,
                  1023, 1024, 1025, 2049, 4095, 4096, 4097, 10007]
        if STRESS:
            widths.extend([81919, 131073, 200011])
        for n in widths:
            for domain in (1, 19, 260, n):
                numbers = tuple(rng.randrange(domain) for _ in range(n))
                for transform in (int, str, lambda x: str(x).encode()):
                    values = tuple(map(transform, numbers))
                    result = self.once(repr, values)
                    self.assertIs(type(result), tuple)
                    self.assertEqual(result, tuple(map(repr, values)))


if __name__ == "__main__":
    unittest.main()
