"""Checks for _fused.first, compiled only with SPEEDUPS_BUILD_FASTPROGRAM=1."""
import gc
from itertools import product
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


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []

    def read(field_name):
        return fields[field_name]

    for changes, items in frames:
        fields.update(changes)
        if fields:
            values = tuple(post(score(x, read)) for x in items)
        else:
            values = tuple(post(score(x)) for x in items)
        if k:
            values = tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])
        answers.append(values)
    return tuple(answers)


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected call")


class BadInt(int):
    __index__ = __int__ = __eq__ = __lt__ = __hash__ = forbidden


class BadName(str):
    __eq__ = __hash__ = __str__ = __len__ = forbidden


class BadTuple(tuple):
    __len__ = __getitem__ = __iter__ = forbidden


@unittest.skipUnless(ENABLED, "build with SPEEDUPS_BUILD_FASTPROGRAM=1 on supported CPython")
class FirstTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        module = _native_build.load(fastprogram.build(directory.name), "_fused")
        cls.first = staticmethod(module.first)

    def check(self, score, post, k, payload):
        expected = direct(score, post, k, payload)
        got = self.first(score, post, k, payload)
        self.assertIs(type(got), tuple)
        for row in got:
            self.assertIs(type(row), tuple)
            self.assertTrue(all(type(value) is int for value in row))
        self.assertEqual(got, expected)

    def test_empty_and_ties(self):
        self.assertEqual(self.first(forbidden, forbidden, 0, ((), ())), ())
        self.check(forbidden, forbidden, 0, ((("x", 1),), (((("x", -4),), ()),)))
        for keys in product((-1, 0, 1), repeat=4):
            for k in (0, 1, 2, 4):
                self.check(int, abs, k, ((), (((), keys), ((), keys[::-1]))))
        for n in (1, 7, 8, 9, 31, 32, 33, 65, 256, 2049):
            for k in (0, 1, n//2, n):
                self.check(abs, int, k, ((), (((), (1,) * n),)))

    def test_conditional_reads_edits_and_replay(self):
        fields = (("a", 2), ("b", 3), ("gate", 0), ("unused", 1))
        calls = []

        def score(x, read):
            calls.append(x)
            key = "a" if read("gate") == 0 else "b"
            return read(field_name=key) + read(key) + x

        batch = (0, 1) * 20
        frames = (((), batch), ((("unused", 4),), batch), ((("b", 7),), batch))
        got = self.first(score, abs, 0, (fields, frames))
        self.assertEqual(calls, [0, 1])
        self.assertEqual(got, ((4, 5) * 20,) * 3)
        frames += (((("gate", 1),), batch), ((("b", -1),), ()), ((("a", 8),), ()),
                   ((), batch), ((("b", -1),), batch), ((("gate", 0),), batch[::-1]))
        self.check(score, abs, 0, (fields, frames))
        self.check(score, abs, 4, (fields, tuple(f for f in frames if f[1])))

    def test_edit_then_untouched_frame(self):
        # The slot for 1 survives a change on an empty or unrelated batch.
        # Its validity must account for that edit even when this batch is silent.
        fields = (("field", 3),)
        for middle in ((), (0,) * 4):
            frames = (((), (1,) * 4), ((("field", 8),), middle), ((), (1,) * 4))
            self.check(lambda x, read: x + read("field"), abs, 0, (fields, frames))

    def test_type_guards(self):
        for args in ((), (abs,), (int, int, 0), (abs, int, 0, ((), ()), 1),
                     (0, int, 0, ((), ())), (int, None, 0, ((), ()))):
            with self.assertRaises(TypeError):
                self.first(*args)
        with self.assertRaises(TypeError):
            self.first(score=abs, post=int, k=0, payload=((), ()))
        for k in (False, 1.0, None, BadInt(0)):
            with self.assertRaises(TypeError):
                self.first(abs, int, k, ((), ()))
        for k in (-1, 2, 1 << 512, -(1 << 512)):
            with self.assertRaises((ValueError, OverflowError)):
                self.first(forbidden, forbidden, k, ((), (((), (2,)),)))
        for payload in (None, BadTuple(((), ())), (), ([], ()), ((), []),
                        ((), (BadTuple(((), ())),)), ((), (({}, ()),)),
                        ((), (((), BadTuple((1,))),)), ((), (((), (1, False)),)),
                        ((), (((), (BadInt(1),)),)), ((1,), ()),
                        (((BadName("n"), 1),), ()), ((("n", BadInt(1)),), ()),
                        ((("n", 1),), ((((BadName("n"), 0),), ()),))):
            with self.assertRaises(TypeError):
                self.first(forbidden, forbidden, 0, payload)
        for payload in (((("", 1),), ()), ((("x", 1), ("x", 2)), ()),
                        ((("x", 1),), (((("x", 1), ("x", 1)), ()),))):
            with self.assertRaises(ValueError):
                self.first(forbidden, forbidden, 0, payload)
        for fields in ((), (("x", 1),)):
            with self.assertRaises(KeyError):
                self.first(forbidden, forbidden, 0, (fields, (((("other", 1),), ()),)))
        for value in (True, BadInt(1), None, (1,), "1", 1.0):
            with self.assertRaises(TypeError):
                self.first(lambda x: value, int, 0, ((), (((), (0,)),)))
            with self.assertRaises(TypeError):
                self.first(int, lambda x: value, 0, ((), (((), (0,)),)))

    def test_expired_handles_threads_and_nested_jobs(self):
        saved, errors = [], []

        def other_thread(read):
            try:
                read("n")
            except RuntimeError:
                errors.append("blocked")

        def score(x, read):
            for old in saved:
                with self.assertRaises(RuntimeError):
                    old("n")
            if x == 2:
                thread = Thread(target=other_thread, args=(read,))
                thread.start()
                thread.join()
                self.assertEqual(self.first(abs, int, 0, ((), (((), (-9,)),))), ((9,),))
            if x % 2 == 0:
                saved.append(read)
            if x < 0:
                raise ArithmeticError
            return read("n") + x

        def post(x):
            gc.collect()
            for handle in saved:
                with self.assertRaises(RuntimeError):
                    handle("n")
            return x

        payload = ((("n", 7),), (((), tuple(range(8))),))
        self.assertEqual(self.first(score, post, 0, payload), (tuple(range(7, 15)),))
        with self.assertRaises(ArithmeticError):
            self.first(score, post, 0, ((("n", 3),), (((), (-2,)),)))
        self.assertEqual(errors, ["blocked"])
        for handle in saved:
            with self.assertRaises(RuntimeError):
                handle("n")

    def test_failed_read_and_failure_release(self):
        def swallow(x, read):
            try:
                read("missing")
            except KeyError:
                return x

        for score, exc in ((swallow, RuntimeError), (lambda x, r: r("missing"), KeyError),
                           (lambda x, r: r(1), TypeError), (lambda x, r: r(""), ValueError)):
            with self.assertRaises(exc):
                self.first(score, int, 0, ((("x", 1),), (((), (0,)),)))
        huge = 1 << 6011
        bad = (((), (huge,) * 90), ((), (huge,) * 89 + (-1,)))

        def fail(x):
            if x < 0:
                raise KeyboardInterrupt
            return x

        before = sys.getrefcount(huge)
        for k, path in product((0, 1, 64), ("score", "post")):
            f, g = (fail, int) if path == "score" else (int, fail)
            for _ in range(30):
                with self.assertRaises(KeyboardInterrupt):
                    self.first(f, g, k, ((), bad))
                self.first(f, g, k, ((), bad[:1]))
        self.assertEqual(sys.getrefcount(huge), before)

        class Task:
            def score(self, x, read):
                return x + read("n")

        task = Task()
        ref = weakref.ref(task)
        self.first(task.score, int, 0, ((("n", huge),), bad))
        del task
        gc.collect()
        self.assertIsNone(ref())

    def test_many_fields_and_hash_collisions(self):
        fields = tuple((str(i), i) for i in range(300))
        step = sys.hash_info.modulus
        keys = (0, 64, 128, 256, -1, -2, step, step * 2, step * 3, -(1 << 3000)) * 10
        frames = (((), keys), ((("0", 5), ("64", 8)), keys),
                  ((("128", 3), ("256", 4)), keys[::-1]), (fields, keys))
        for k in (0, 1, 40, len(keys)):
            self.check(lambda x, r: x + r(str(x % 300)), abs, k, (fields, frames))
        with self.assertRaises(ValueError):
            self.first(abs, int, 0, (fields, (((("0", 1), ("0", 2)), ()),)))

    def test_seeded_jobs(self):
        rng = Random(209171)
        for i in range(650 if STRESS else 80):
            fields = rng.choice((0, 1, 4, 63, 64, 65, 90, 277))
            names = ("\0", "\ud800", "field\0key", "金") + tuple(str(j) for j in range(300))
            names = names[:fields]
            initial = tuple((key, j - 3) for j, key in enumerate(names))
            k = rng.choice((0, 0, 0, 1, 2, 7, 33, 72))
            frames = []
            for _ in range(rng.randint(1, 16)):
                changes = tuple((key, rng.randrange(-8, 10))
                                for key in rng.sample(names, rng.randrange(min(fields, 15) + 1)))
                if frames and rng.randrange(4) == 0:
                    items = frames[-1][1]
                else:
                    n = max(k, rng.choice((0, 1, 7, 8, 33, 64, 81, 512)))
                    items = tuple(rng.randrange(-19, 30) for _ in range(n))
                frames.append((changes, items))

            def tracked(x, read):
                gate = read(names[0])
                y = x + read(names[(gate-x) % fields])
                return y if y < 10 else x + read(names[(3*y) % fields])

            def post(y):
                return (y % 7 - 3) * (1 << 150)

            self.check(tracked if fields else abs, post, k, (initial, tuple(frames)))


if __name__ == "__main__":
    unittest.main()
