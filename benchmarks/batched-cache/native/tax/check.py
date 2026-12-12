"""Bounded, synthetic checks for the direct and built-in LRU list loops."""

import argparse
import gc
from itertools import product
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
import unittest
from weakref import ref

from build import build


class Opaque:
    __slots__ = ("__weakref__",)
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared an answer")

    def __bool__(self):
        raise AssertionError("tested an answer")


class Checks(unittest.TestCase):
    def replay(self, method, frames, k):
        # A literal recency list is the independent oracle. Direct serves
        # every request. LRU drops the oldest immediately on every full miss.
        answers = {}
        samples = [None, False, 0, b"", "", (), float("nan")]
        for row in frames:
            for q in row:
                if q not in answers:
                    answers[q] = samples.pop() if samples else Opaque()
        calls, pulls, reused = [], [], []

        def evaluate(q):
            calls.append(q)
            return answers[q]

        def rows():
            for i, row in enumerate(frames):
                pulls.append(i)
                reused[:] = row
                yield reused
            pulls.append(None)

        stream = method(evaluate, rows(), k)
        self.assertEqual((pulls, calls), ([], []))
        live, saved = [], []
        for i, ids in enumerate(frames):
            misses = []
            for q in ids:
                if method is direct:
                    misses.append(q)
                else:
                    if q in live:
                        live.remove(q)
                    else:
                        misses.append(q)
                        if len(live) == k:
                            live.pop(0)
                    live.append(q)
            got = next(stream)
            self.assertEqual(len(pulls), i + 1)
            self.assertEqual(calls, misses)
            calls.clear()
            self.assertIs(type(got), list)
            self.assertIsNot(got, reused)
            self.assertEqual(reused, ids)
            reused.clear()
            self.assertEqual(len(got), len(ids))
            self.assertTrue(all(v is answers[q] for v, q in zip(got, ids)))
            if i % 3 == 0:
                got.clear()
            saved.append((got, got.copy()))
        self.assertEqual(len({id(row) for row, _ in saved}), len(frames))
        with self.assertRaises(StopIteration):
            next(stream)
        self.assertIsNone(pulls[-1])
        for actual, prior in saved:
            self.assertEqual(len(actual), len(prior))
            self.assertTrue(all(a is b for a, b in zip(actual, prior)))

    def test_short_streams(self):
        labels = ["", "a", "Ω", "a\0b"]
        for method in (direct, run):
            self.replay(method, [], 1)
            for k in (1, 2, 4):
                for word in product(labels, repeat=4):
                    self.replay(method, [labels[:k], list(word), [], labels[::-1]], k)

    def test_wide_and_equal_ids(self):
        rng = Random(18704)
        keys = ["é", "e\u0301", "\ud800", "𝔸", "", "\0"] + [f"id-{i}" for i in range(96)]
        frames = [[("!" + q)[1:] for q in rng.choices(keys, k=rng.randrange(90))]
                  for _ in range(80)]
        for method in (direct, run):
            for k in (1, 16, 64, 2**100):
                self.replay(method, frames, k)

    def test_immediate_eviction_and_stream_isolation(self):
        for method, first, second in ((direct, "aabca", "a"), (run, "abca", "")):
            log = []

            def f(q):
                log.append(q)
                return q

            a, b = [method(f, [list("aabca"), ["a"]], 2) for _ in range(2)]
            for stream in a, b:
                self.assertEqual(next(stream), list("aabca"))
            for stream in b, a:
                self.assertEqual(next(stream), ["a"])
            self.assertEqual("".join(log), first * 2 + second * 2)

    def test_validation(self):
        class Row(list):
            pass

        class ID(str):
            pass

        for method in (direct, run):
            for k in (True, None, 1.0):
                with self.assertRaises(TypeError):
                    next(method(str, [], k))
            for k in (0, -1, -2**100):
                with self.assertRaises(ValueError):
                    next(method(str, [], k))
            with self.assertRaises(TypeError):
                next(method(None, [], 1))
            for bad in ((), Row(["a"]), [ID("a")], ["a", 0], [b"a"]):
                with self.assertRaises(TypeError):
                    next(method(str, [bad], 1))
        for args in ((), (str,), (None, []), (str, ()), (str, [], 1)):
            with self.assertRaises(TypeError):
                native.serve(*args)

    def test_errors_and_cutoff(self):
        for method in (direct, run):
            for error in (StopIteration("stop"), LookupError("original")):
                calls = []

                def fn(q):
                    calls.append(q)
                    if q == "bad":
                        raise error
                    return q

                stream = method(fn, [["ok"], ["a", "bad", "ignored"], ["late"]], 2)
                self.assertEqual(next(stream), ["ok"])
                if isinstance(error, StopIteration):
                    with self.assertRaises(RuntimeError) as caught:
                        next(stream)
                    self.assertIs(caught.exception.__cause__, error)
                else:
                    with self.assertRaises(LookupError) as caught:
                        next(stream)
                    self.assertIs(caught.exception, error)
                self.assertEqual(calls, ["ok", "a", "bad"])
                with self.assertRaises(StopIteration):
                    next(stream)

            def source():
                yield ["a"]
                raise ArithmeticError("source")

            stream = method(str, source(), 1)
            self.assertEqual(next(stream), ["a"])
            with self.assertRaises(ArithmeticError):
                next(stream)

            def recurse(q):
                return next(stream)

            stream = method(recurse, [["x"]], 1)
            with self.assertRaises(ValueError):
                next(stream)

    def test_lifetime(self):
        for method in (direct, run):
            for end in ("close", "abandon", "exhaust"):
                bank = []

                class Owner:
                    def __call__(self, q):
                        value = Opaque()
                        bank.append(ref(value))
                        return value

                evaluator = Owner()
                owner = ref(evaluator)
                stream = method(evaluator, [list("abcd"), []], 2)
                del evaluator
                result = next(stream)
                self.assertTrue(all(r() is not None for r in bank))
                del result
                self.assertEqual([i for i, r in enumerate(bank) if r() is not None],
                                 [2, 3] if method is run else [])
                if end == "close":
                    stream.close()
                elif end == "abandon":
                    del stream
                else:
                    self.assertEqual(list(stream), [[]])
                gc.collect()
                self.assertIsNone(owner())
                self.assertTrue(all(r() is None for r in bank))

    def test_no_retained_input_or_output(self):
        old = (b"z" * 10007).decode("ascii")

        def source():
            yield [old, "last"]
            yield []

        for method in (direct, run):
            baseline = sys.getrefcount(old)
            stream = method(lambda q: q, source(), 1)
            row = next(stream)
            self.assertIs(row[0], old)
            del row
            self.assertEqual(sys.getrefcount(old), baseline)
            self.assertEqual(list(stream), [[]])

    def test_badly_behaved_callback_cannot_shorten_past_bounds(self):
        # Deliberately outside the stable-input contract.
        for method in (direct, run):
            ids = ["a", "b"]

            def bad(q):
                ids.clear()
                return q

            with self.assertRaises(IndexError):
                next(method(bad, [ids], 1))


def main():
    global native, run, direct
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--built", type=Path, help="reuse a compiled helper directory")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        path = build(tmp).parent if args.built is None else args.built.resolve()
        sys.path.insert(0, str(path))
        import _invoke as native
        if Path(native.__file__).resolve().parent != path:
            raise RuntimeError("unexpected extension path")
        from invoke import direct, run
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
        result = unittest.TextTestRunner().run(suite)
        if not result.wasSuccessful():
            raise SystemExit(1)


if __name__ == "__main__":
    main()
