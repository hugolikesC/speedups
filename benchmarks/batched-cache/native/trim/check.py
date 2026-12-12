"""Synthetic differential and lifetime checks. No application inputs or timing."""
from argparse import ArgumentParser
import gc
from itertools import permutations, product
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
import unittest
from weakref import ref

from build import build


class Opaque:
    """A shareable result with no usable hashing, equality or truth test."""
    __slots__ = ("__weakref__",)
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared answers")

    def __bool__(self):
        raise AssertionError("tested answer truthiness")


class Tests(unittest.TestCase):
    def differential(self, frames, k):
        # Reference model built from a list of last touches, with a separate
        # per-row set of initially unavailable IDs already evaluated.
        calls, log, stream_buffer = [], [], []
        bank = {}
        variants = [None, False, 0, b"", "", 2**100, (), frozenset(), float("nan")]
        for ids in frames:
            for q in ids:
                if q not in bank:
                    bank[q] = variants[len(bank)] if len(bank) < len(variants) else Opaque()

        def evaluate(q):
            self.assertIs(type(q), str)
            calls.append(q)
            return bank[q]

        def rows():
            for i, ids in enumerate(frames):
                stream_buffer[:] = ids
                log.append(i)
                yield stream_buffer
            log.append(None)

        output = run(evaluate, rows(), k)
        self.assertEqual(log, [])
        self.assertIs(iter(output), output)
        residents, retained = [], []
        for i, ids in enumerate(frames):
            start = set(residents)
            expected_calls = []
            for q in ids:
                if q not in start:
                    expected_calls.append(q)
                    start.add(q)
            # Deduplicate from the right, preserving order of last occurrence.
            last = list(dict.fromkeys(reversed(residents + ids)))
            residents = last[:k][::-1]
            row = next(output)
            self.assertEqual(len(log), i + 1)
            self.assertEqual(stream_buffer, ids)
            self.assertEqual(calls, expected_calls)
            calls.clear()
            self.assertIs(type(row), list)
            self.assertIsNot(row, stream_buffer)
            self.assertEqual(len(row), len(ids))
            stream_buffer.clear()
            for actual, q in zip(row, ids, strict=True):
                self.assertIs(actual, bank[q])
            if i % 3 == 0:
                row.clear()
            retained.append((row, row.copy()))
        with self.assertRaises(StopIteration):
            next(output)
        self.assertEqual(calls, [])
        self.assertEqual(len({id(r) for r, _ in retained}), len(frames))
        for row, prior in retained:
            self.assertEqual(len(row), len(prior))
            self.assertTrue(all(a is b for a, b in zip(row, prior)))

    def test_short_words(self):
        labels = ["", "A", "Ω", "A\0B"]
        for k in (1, 2, 3, 4):
            for word in product(labels, repeat=4):
                self.differential([labels[:k], list(word), [], labels[::-1], list(word)], k)
        self.differential([], 1)

    def test_growth_collisions_and_recurring_keys(self):
        # Force wraparound and long probes without relying on a specific hash seed.
        collision = []
        i = 0
        while len(collision) < 120:
            q = "clash" + str(i)
            if hash(q) & 255 == 255:
                collision.append(q)
            i += 1
        rng = Random(129033)
        labels = ["é", "e\u0301", "\0", "\ud800", "🐚", ""] + collision
        labels.extend(f"key/{i}" for i in range(220))
        frames = [collision, collision[::-1], [], labels, labels + labels[::-1]]
        for _ in range(190):
            ids = rng.choices(labels, k=rng.choice((0, 1, 4, 16, 33, 64, 128, 400)))
            frames.append([("!" + q)[1:] for q in ids])
        for k in (1, 3, 4, 5, 8, 15, 16, 17, 63, 64, 65, 119, 128, 257, 2**100):
            self.differential(frames, k)

    def check_ownership(self, frames, k):
        # A fresh weakly observable generation per miss distinguishes a
        # correct answer from an accidental reuse of an old equal answer.
        calls = []

        def evaluate(q):
            token = Opaque()
            calls.append((q, ref(token)))
            return token

        serve = make(evaluate, k)
        resident = {}  # Oldest first, values are weak references only.
        for ids in frames:
            calls.clear()
            row = serve(ids)
            self.assertEqual([q for q, _ in calls],
                             [q for q in dict.fromkeys(ids) if q not in resident])
            expected = {**resident, **dict(calls)}
            self.assertEqual(len(row), len(ids))
            for i, q in enumerate(ids):
                self.assertIs(row[i], expected[q]())
            del row

            latest = list(dict.fromkeys(reversed([*resident, *ids])))[:k]
            resident = {q: expected[q] for q in reversed(latest)}
            for q, weak in expected.items():
                self.assertEqual(weak() is not None, q in resident)
            # White-box check of this type's GC visitor. It visits the
            # evaluator, then exactly one key/value pair per live slot.
            owned = gc.get_referents(serve)
            self.assertEqual(len(owned), 1 + 2 * len(resident))
            self.assertIs(owned[0], evaluate)
            self.assertEqual(owned[1::2], latest)
            for i, q in enumerate(latest):
                self.assertIs(owned[2 + 2 * i], resident[q]())
            del owned
        del serve
        self.assertTrue(all(weak() is None for weak in resident.values()))

    def test_wrapped_clusters_and_skipped_home_slots(self):
        def at(home):
            for n in range(10000):
                q = f"home/{home}/{n}"
                if hash(q) & 7 == home:
                    yield q

        # In a fresh eight-slot table, four insertions occupy 7, 0, 1, 2.
        # Deleting slot 7 must skip the key at home 0, then move the key
        # displaced from 7 and subsequently the key displaced from 1.
        seven = at(7)
        a, c = next(seven), next(seven)
        b, d = next(at(0)), next(at(1))
        for touches in permutations((a, b, c)):
            self.check_ownership([[a, b, c], list(touches), [d], [a, d, c, b],
                                  [d], [b], [a], [c], [a, a, c, d], []], 3)

    def test_singleton_overflow_and_bulk_shrink(self):
        labels = [f"rotating/{i}" for i in range(4096)]
        for k in (1, 2, 3, 4, 7, 8, 15, 16, 17, 63, 64, 65, 257, 1024):
            frames = [labels[:k], []]
            for i in range(96):
                frames.append([labels[k + i]])
                if i % 9 == 0:
                    frames.append([labels[i % k], labels[k + i], labels[i % k]])
            frames.extend([labels, [], labels[-k:]])
            frames.extend([[q] for q in labels[:32]])
            self.check_ownership(frames, k)

    def test_long_cluster_with_fresh_equal_queries(self):
        keys = []
        i = 0
        while len(keys) < 170:
            q = f"wrap/{i}"
            if hash(q) & 255 == 254:
                keys.append(q)
            i += 1
        rng = Random(50219)
        frames = [keys[:63]]
        for _ in range(400):
            ids = rng.choices(keys, k=rng.choice([1, 1, 1, 3, 9]))
            frames.append([("!" + q)[1:] for q in ids])
        self.check_ownership(frames, 63)

    def test_types_and_lazy_validation(self):
        class Number(int):
            pass

        class Batch(list):
            pass

        class Key(str):
            pass

        for n in (False, True, 1.0, Number(1), None, "1"):
            rows = run(str, [], n)
            with self.assertRaises(TypeError):
                next(rows)
        for n in (0, -1, -(2**100)):
            rows = run(str, [], n)
            with self.assertRaises(ValueError):
                next(rows)
        rows = run(None, [], 1)
        with self.assertRaises(TypeError):
            next(rows)
        for bad in (None, (), "x", Batch(["x"]), [0], [False], [None], [Key("x")], [[]]):
            it = run(str, [["x"], bad], 1)
            self.assertEqual(next(it), ["x"])
            with self.assertRaises(TypeError):
                next(it)
        for args in ((), (None, 1), (str, True), (str, 1, 2)):
            with self.assertRaises(TypeError):
                make(*args)
        serve = make(str, 1)
        with self.assertRaises(TypeError):
            type(serve)()
        with self.assertRaises(TypeError):
            serve(ids=[])

    def test_independent_interleaved_streams(self):
        calls = []

        def fn(q):
            calls.append(q)
            return q

        a, b = (run(fn, [["x"], ["x"]], 1) for _ in range(2))
        for stream in a, b, b, a:
            self.assertEqual(next(stream), ["x"])
        self.assertEqual(calls, ["x", "x"])

    def test_callback_and_source_errors(self):
        for original in (ValueError("bad"), StopIteration("bad")):
            def fn(q):
                if q == "bad":
                    raise original
                return q

            it = run(fn, [["ok"], ["ok", "new", "bad"], ["late"]], 1)
            self.assertEqual(next(it), ["ok"])
            if type(original) is StopIteration:
                with self.assertRaises(RuntimeError) as caught:
                    next(it)
                self.assertIs(caught.exception.__cause__, original)
            else:
                with self.assertRaises(ValueError) as caught:
                    next(it)
                self.assertIs(caught.exception, original)
            with self.assertRaises(StopIteration):
                next(it)

        def rows():
            yield ["ok"]
            raise LookupError("source")

        it = run(str, rows(), 1)
        self.assertEqual(next(it), ["ok"])
        with self.assertRaisesRegex(LookupError, "source"):
            next(it)

    def test_snapshot_survives_hostile_mutation(self):
        # Beyond the pure-callback contract, deliberately destroy a live input.
        keys = ["start", "other", "last"] * 20
        saved = keys.copy()

        def fn(q):
            keys.clear()
            keys.extend(["!"] * 12000)
            gc.collect()
            return q

        self.assertEqual(next(run(fn, [keys], 1)), saved)

    def test_same_cache_reentry_and_distinct_cache_nesting(self):
        other = make(str.upper, 1)

        def fn(q):
            with self.assertRaises(RuntimeError):
                serve(["unexpected"])
            gc.collect()
            return other([q])[0]

        serve = make(fn, 2)
        self.assertEqual(serve(["a", "b", "c", "a"]), ["A", "B", "C", "A"])
        self.assertEqual(serve(["a", "b"]), ["A", "B"])

    def test_finalizers_during_trim_and_error_cleanup(self):
        events = []

        class Probe:
            def __del__(self):
                try:
                    serve(["nested"])
                except RuntimeError:
                    events.append("blocked")
                else:
                    events.append("accepted")

        def fn(q):
            if q == "bad":
                raise ValueError("original")
            return Probe() if q == "probe" else q

        serve = make(fn, 1)
        serve(["probe"])
        self.assertEqual(serve(["other"]), ["other"])
        self.assertEqual(events, ["blocked"])
        with self.assertRaisesRegex(ValueError, "original"):
            serve(["probe", "bad"])
        self.assertEqual(events, ["blocked", "blocked"])
        self.assertEqual(serve(["after"]), ["after"])
        serve(["probe"])
        self.assertEqual(serve(["new"] + [str(i) for i in range(128)])[0], "new")
        self.assertEqual(events, ["blocked"] * 3)

    def test_unretained_output_and_cleanup(self):
        bank = {}

        class Owner:
            def __call__(self, q):
                value = Opaque()
                bank[q] = ref(value)
                return value

        for action in ("close", "exhaust", "abandon"):
            bank.clear()
            owner = Owner()
            reference = ref(owner)
            it = run(owner, [[str(i) for i in range(64)], []], 16)
            del owner
            row = next(it)
            self.assertTrue(all(r() is not None for r in bank.values()))
            del row
            self.assertEqual([k for k, r in bank.items() if r() is not None],
                             [str(i) for i in range(48, 64)])
            if action == "close":
                it.close()
            elif action == "exhaust":
                self.assertEqual(list(it), [[]])
            else:
                del it
            gc.collect()
            self.assertIsNone(reference())
            self.assertTrue(all(r() is None for r in bank.values()))

    def test_identity_answer_releases_input_and_output_lists(self):
        # A result can be the very same string as its input. A suspended
        # generator retaining *either* list would keep this old object alive.
        bank = {"old": (b"z" * 123457).decode("ascii")}

        def ids():
            yield [bank["old"], "last"]
            yield []

        baseline = sys.getrefcount(bank["old"])
        it = run(lambda q: q, ids(), 1)
        row = next(it)
        self.assertIs(row[0], bank["old"])
        del row
        self.assertEqual(sys.getrefcount(bank["old"]), baseline)
        self.assertEqual(next(it), [])

    def test_cycles_through_callable_and_answer(self):
        class Node:
            def __call__(self, q):
                result = Node()
                result.link = self.link
                return result

        owner = Node()
        owner.link = make(owner, 1)
        self.assertTrue(gc.is_tracked(owner.link))
        item = owner.link(["x"])[0]
        refs = ref(item), ref(owner)
        del item, owner
        gc.collect()
        self.assertTrue(all(r() is None for r in refs))


def main():
    global make, run
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--built", type=Path, help="reuse an explicitly built extension directory")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        if args.built is None:
            directory = build(tmp).parent
        else:
            directory = args.built.resolve()
        sys.path.insert(0, str(directory))
        import _trim
        if Path(_trim.__file__).parent.resolve() != directory:
            raise RuntimeError("unexpected extension location")
        from trim import run
        make = _trim._make
        print(sys.version.split()[0], Path(_trim.__file__).name, flush=True)
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
        result = unittest.TextTestRunner(verbosity=1).run(suite)
        if not result.wasSuccessful():
            raise SystemExit(1)


if __name__ == "__main__":
    main()
