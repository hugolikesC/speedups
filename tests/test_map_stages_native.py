"""Optional native map_stages equivalence, bounded ownership and failure checks."""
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
    raise AssertionError("unexpected user operation")


class BadInt(int):
    __hash__ = __eq__ = __ne__ = __index__ = __int__ = forbidden


class BadText(str):
    __hash__ = __eq__ = __ne__ = __len__ = __str__ = forbidden


class BadBytes(bytes):
    __hash__ = __eq__ = __ne__ = __len__ = __bytes__ = forbidden


class BadTuple(tuple):
    __hash__ = __eq__ = __len__ = __getitem__ = __iter__ = forbidden


class Answer:
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = forbidden


@unittest.skipUnless(ENABLED, "build with SPEEDUPS_BUILD_FASTPROGRAM=1 on supported CPython")
class StagesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        binary = fastprogram.build(directory.name)
        cls.stages = staticmethod(_native_build.load(binary, "_fused").map_stages)

    def compare(self, prepare, finish, items):
        expected = tuple(map(finish, map(prepare, items)))
        got = self.stages(prepare, finish, items)
        self.assertIs(type(got), tuple)
        self.assertEqual(got, expected)
        self.assertTrue(all(type(x) is type(y) for x, y in zip(got, expected)))

    def test_arguments(self):
        for args in ((), (str,), (str, len), (str, len, (), 1), (None, str, ()),
                     (int, False, ()), (str, len, []), (str, len, BadTuple((2,)))):
            with self.assertRaises(TypeError):
                self.stages(*args)
        with self.assertRaises(TypeError):
            self.stages(prepare=int, finish=abs, items=())
        self.assertEqual(self.stages(forbidden, forbidden, ()), ())
        self.assertEqual(self.stages(abs, str, (-11,)), ("11",))

    def test_unique_input_repeated_intermediate(self):
        events = []

        def prepare(x):
            events.append(("prepare", x))
            return x % 11

        def finish(x):
            events.append(("finish", x))
            return x**4

        items = tuple(range(8192))
        ordered = [("prepare", i) for i in items[11:]]
        prefix = [(method, x) for x in range(11) for method in ("prepare", "finish")]
        for _ in range(2):
            events.clear()
            self.assertEqual(self.stages(prepare, finish, items), tuple((i % 11)**4 for i in items))
            self.assertEqual(events, prefix + ordered)
        events.clear()
        items = (1, 2, 12) * 4096
        self.assertEqual(self.stages(prepare, finish, items), (1, 16, 1) * 4096)
        self.assertEqual(events, [("prepare", 1), ("finish", 1), ("prepare", 2),
                                  ("finish", 2), ("prepare", 12)])

    def test_mixed_and_opaque_values(self):
        untrusted = (BadInt(1), BadText("x"), BadBytes(b"x"), BadTuple((1,)), Answer(),
                     None, 1.0, True, [], {}, -0.0)
        for item in untrusted:
            items = (item,) * 3000
            visited = []

            def invoke(key):
                visited.append(id(key))
                return key

            got = self.stages(invoke, invoke, items)
            self.assertEqual(visited, [id(item)] * (2 * len(items)))
            self.assertTrue(all(x is item for x in got))

        mixed = (1, 1.0, True, "same", b"same", False, BadInt(1), BadText("same"),
                 BadBytes(b"same"), -0.0, 0.0, None, Answer(), [1])
        items = tuple(range(len(mixed)*500))

        def distinguish(value):
            if type(value) is float:
                return float.hex(value)
            return type(value).__name__

        self.compare(lambda i: mixed[i % len(mixed)], distinguish, items)
        self.compare(lambda x: x, distinguish, mixed * 500)
        self.compare(lambda x: x, distinguish, (1,) * 8192 + (BadInt(1),))
        self.compare(lambda x: x, distinguish, ("same",) * 8192 + (BadText("same"),))

    def test_arbitrary_answers(self):
        answers = (None, False, 0, (), float("nan"), NotImplemented, Ellipsis, frozenset(), Answer())
        for items in (tuple(range(8192)), tuple(range(len(answers))) * 1024):
            reply = self.stages(lambda x: x % len(answers), answers.__getitem__, items)
            self.assertEqual(len(reply), len(items))
            self.assertTrue(all(a is answers[x % len(answers)] for a, x in zip(reply, items)))

    def test_collisions_and_fresh_equal_values(self):
        modulus = sys.hash_info.modulus
        huge = 1 << 5200
        values = (-1, -2, huge, -huge, 0, -modulus) + tuple(modulus*i for i in range(70))
        self.compare(lambda x: x, lambda x: (x, -x), values*85)
        self.compare(lambda x: values[x % len(values)], lambda x: -x, tuple(range(16384)))
        for label in ("é\ud800\0カナ", "x"*180, "many words", "text"):
            for binary in (False, True):
                def prepare(x):
                    if binary:
                        return label.encode("utf8", "surrogatepass")
                    return (label + "!")[:-1]

                def finish(x):
                    seen.append(x)
                    return x[::-1]

                seen = []
                items = tuple(range(4097))
                self.assertIsNot(prepare(0), prepare(1))
                self.assertEqual(self.stages(prepare, finish, items), (prepare(0)[::-1],)*len(items))
                self.assertEqual(seen, [prepare(0)])

    def test_midstream_changes(self):
        items = tuple(range(20480))
        seen = []

        def prepare(x):
            return x % 4 if 4096 <= x < 16384 else x

        def finish(x):
            seen.append(x)
            return x+5

        self.assertEqual(self.stages(prepare, finish, items), tuple(prepare(x)+5 for x in items))
        self.assertLess(len(seen), 10000)
        for period in (64, 128, 256, 512):
            seen.clear()
            reply = self.stages(lambda x: x % period, finish, items[:1024])
            self.assertEqual(reply, tuple(x % period + 5 for x in items[:1024]))
            self.assertLess(len(seen), 1024)

    def test_fail_fast_and_release(self):
        class Finished(StopIteration):
            pass

        for phase in ("prepare", "finish"):
            for exc in (StopIteration, Finished, ArithmeticError, KeyboardInterrupt,
                        LookupError, ModuleNotFoundError):
                refs, events = [], []
                items = (3, 5, 7, -1, 9)

                def prepare(x):
                    events.append(("prepare", x))
                    if phase == "prepare" and x < 0:
                        raise exc()
                    return x

                def finish(x):
                    events.append(("finish", x))
                    if phase == "finish" and x < 0:
                        raise exc()
                    answer = Answer()
                    refs.append(weakref.ref(answer))
                    return answer

                error = RuntimeError if issubclass(exc, StopIteration) else exc
                with self.assertRaises(error):
                    self.stages(prepare, finish, items)
                prior = [(method, i) for i in items[:3] for method in ("prepare", "finish")]
                prior.append(("prepare", -1))
                if phase == "finish":
                    prior.append(("finish", -1))
                self.assertEqual(events, prior)
                self.assertTrue(all(ref() is None for ref in refs))
                self.assertEqual(self.stages(abs, str, (-4,)), ("4",))

        refs = []

        def hold(value):
            token = Answer()
            refs.append(weakref.ref(token))
            return token

        def reject(value):
            raise ZeroDivisionError

        with self.assertRaises(ZeroDivisionError):
            self.stages(hold, reject, (0,))
        self.assertIsNone(refs[0]())

    def test_no_hidden_or_unbounded_ownership(self):
        pool = tuple((1 << 140) + i for i in range(9000))
        items = tuple(range(len(pool) * 2))
        counts = []
        answer = Answer()

        def references():
            return sum(map(sys.getrefcount, pool))

        def prepare(i):
            if i == len(items) - 1:
                counts.append(references() - before)
            return pool[0 if not i % 2 else i//2]

        def finish(key):
            return answer

        def interrupt(key):
            if key == pool[-1]:
                raise KeyboardInterrupt
            return answer

        answer_before = sys.getrefcount(answer)
        before = references()
        reply = self.stages(prepare, finish, items)
        self.assertEqual(sys.getrefcount(answer), answer_before + len(items))
        self.assertEqual(references(), before)
        del reply
        for _ in range(3):
            with self.assertRaises(KeyboardInterrupt):
                self.stages(prepare, interrupt, items)
        self.assertEqual(sys.getrefcount(answer), answer_before)
        self.assertEqual(references(), before)
        self.assertTrue(all(0 < n <= 4096 for n in counts))
        self.assertEqual(len(counts), 4)

    def test_gc_nested_calls_threads_and_recursion(self):
        replies = []

        def another():
            replies.append(self.stages(abs, str, (-2,) * 128))

        def prepare(x):
            if x == 0:
                thread = Thread(target=another)
                thread.start()
                thread.join()
            return x % 3

        def finish(x):
            gc.collect()
            return self.stages(str, len, (x,) * 5)

        self.assertEqual(self.stages(prepare, finish, tuple(range(9000))), ((1,)*5,)*9000)
        self.assertEqual(replies, [("2",)*128])

        def rec(x):
            return self.stages(int, rec, (x,))[0]

        limit = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(120)
            with self.assertRaises(RecursionError):
                self.stages(rec, abs, (0,))
        finally:
            sys.setrecursionlimit(limit)

    def test_seeded_boundaries(self):
        rng = Random(143187717)
        widths = [1, 7, 8, 16, 31, 32, 33, 48, 63, 64, 65, 128, 511, 512,
                  1023, 1024, 1025, 4095, 4096, 4097, 10241]
        if STRESS:
            widths.extend([16385, 98311])
        for n in widths:
            for domain in (1, 11, 200, n):
                items = tuple(rng.randrange(domain) for _ in range(n))
                modulus = max(1, domain // 9)
                self.compare(lambda x: x % modulus, lambda x: x*x, items)
                self.compare(lambda x: str(x % modulus), str.swapcase, items)
                self.compare(lambda x: str(x % modulus).encode(), bytes.upper, items)


if __name__ == "__main__":
    unittest.main()
