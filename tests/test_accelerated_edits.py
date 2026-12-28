"""Independent answer and work checks for explicit ordered reductions."""
from operator import add
from random import Random
from struct import pack, unpack
import unittest

from speedups._edited import Edited, EditStats


def bits(value):
    if type(value) is tuple:
        return "tuple", tuple(map(bits, value))
    if type(value) is float:
        return "float", pack("<d", value)
    if type(value) is complex:
        return "complex", pack("<dd", value.real, value.imag)
    return type(value).__name__, value


def chain(left, right):
    # Perform the left affine transformation, then the right.
    a, b = left
    c, d = right
    return a * c, b * c + d


def affine(item):
    return (-1 if item % 2 else 1), item * item - 5


def reference(items):
    # Images of 0 and 1 determine the entire affine function.
    x, y = 0, 1
    for item in items:
        a, b = affine(item)
        x, y = a * x + b, a * y + b
    return y - x, x


class EditedTests(unittest.TestCase):
    def test_sequential_offsets_and_empty(self):
        for mode in ("auto", "direct", "reuse"):
            e = Edited(lambda x: x, chain, (1, 0), strategy=mode, verify=True)
            self.assertEqual(e.stats, EditStats())
            with self.assertRaises(RuntimeError):
                e.batch(())
            self.assertEqual(e.apply(()), (1, 0))
            self.assertEqual(e.edit(0, 0, ((2, 1), (3, 4))), (6, 7))
            self.assertEqual(e.batch(((0, 1, ()), (1, 1, ((2, 1),)))), (6, 9))
            self.assertEqual(e.batch(()), (6, 9))
            self.assertEqual(e.apply(((2, 1), (3, 4))), (6, 7))
            self.assertEqual(e.edit(0, 2, ()), (1, 0))
            self.assertEqual(e.stats.verified_items, e.stats.direct_items)
            s = e.stats
            e.clear()
            self.assertEqual(e.stats, s._replace(length=0, entries=0, strategy="empty"))
            with self.assertRaises(RuntimeError):
                e.edit(0, 0, ())

    def test_mixed_exact_types_and_retained_replies(self):
        nan = unpack("<d", bytes.fromhex("120000000000f87f"))[0]
        values = (0, False, 0.0, -0.0, 1, True, 1.0, complex(-0.0, 0.0),
                  complex(0.0, -0.0), nan, -nan, "x", b"x", None, (0, False, -0.0))
        e = Edited(lambda x: (x,), add, (), verify=True)
        saved = e.apply(values)
        for x in values:
            self.assertEqual(bits(e.edit(0, 1, (x,))), bits((x,) + values[1:]))
        actual = e.apply(values[::-1])
        self.assertEqual(bits(actual), bits(values[::-1]))
        e.clear()
        self.assertEqual(bits(saved), bits(values))
        self.assertEqual(bits(actual), bits(values[::-1]))

    def test_none_can_be_a_value_or_identity(self):
        def first(a, b):
            return b if a is None else a

        e = Edited(lambda x: x, first, None, verify=True)
        self.assertIsNone(e.apply((None,) * 90))
        self.assertEqual((e.stats.projected, e.stats.hits), (1, 89))
        self.assertEqual(e.edit(32, 33, (0,)), 0)
        self.assertIs(e.edit(1, 2, (False,)), False)
        self.assertIsNone(e.edit(0, 33, ()))

    def test_invalid_arguments_and_offsets(self):
        class Child(tuple):
            pass

        for args in ((None, add, 0), (int, 0, 0), (int, add, ([],))):
            with self.assertRaises(TypeError):
                Edited(*args)
        for options in ({"capacity": False}, {"verify": 1}, {"strategy": b"auto"}):
            with self.assertRaises(TypeError):
                Edited(int, add, 0, **options)
        for options in ({"capacity": -1}, {"strategy": "unknown"}):
            with self.assertRaises(ValueError):
                Edited(int, add, 0, **options)
        e = Edited(int, add, 0)
        self.assertEqual(e.apply((1, 2, 3)), 6)
        before = e.stats
        for invalid in ([], Child((1,)), ({"k": 0},), ((), ([],))):
            with self.assertRaises(TypeError):
                e.apply(invalid)
        for bad, error in [
            ([], TypeError), (([0, 1, ()],), TypeError), (((0, 1),), ValueError),
            (((False, 1, ()),), TypeError), (((0, 1.0, ()),), TypeError),
            (((0, 3, [2]),), TypeError), (((0, 3, Child(())),), TypeError),
            (((0, 1, ([],)), (0, 1, ())), TypeError),
            (((-1, 0, ()),), ValueError), (((0, 1 << 500, ()),), ValueError),
            (((2, 1, ()),), ValueError), (((0, 2, ()), (1, 2, ())), ValueError),
        ]:
            with self.assertRaises(error):
                e.batch(bad)
            self.assertEqual(e.stats, before)
        self.assertEqual(e.edit(1, 2, (7,)), 11)

    def test_failed_transaction_does_not_warm_the_cache(self):
        def project(i):
            if i < 0:
                raise ArithmeticError
            return i

        def merge(a, b):
            if b == 10000:
                raise KeyError
            return a + b

        for strategy in ("reuse", "auto", "direct"):
            e = Edited(project, merge, 0, strategy=strategy)
            self.assertEqual(e.apply((2, 3, 4)), 9)
            prior = e.stats
            for bad, error in ((-1, ArithmeticError), (10000, KeyError)):
                with self.assertRaises(error):
                    e.batch(((0, 1, (50,)), (2, 3, (bad,))))
                self.assertEqual(e.stats, prior)
            self.assertEqual(e.edit(0, 1, (50,)), 57)
            self.assertEqual(e.stats.projected - prior.projected, 3 if strategy == "direct" else 1)

    def test_transient_edits_and_reentry(self):
        def project(i):
            if i == 90:
                raise StopIteration
            if i == 91:
                e.clear()
            if i == 92:
                return []
            return i

        for mode in ("reuse", "direct", "auto"):
            e = Edited(project, add, 0, strategy=mode)
            e.apply((1, 2, 3))
            self.assertEqual(e.batch(((1, 1, (90, 91)), (1, 3, (5,)))), 11)
            prior = e.stats
            for val, error in ((90, RuntimeError), (91, RuntimeError), (92, TypeError)):
                with self.assertRaises(error):
                    e.edit(0, 1, (val,))
                self.assertEqual(e.stats, prior)
            self.assertEqual(e.batch(()), 11)

    def test_verify_exposes_bad_laws_before_commit(self):
        # Two-sided identity, deliberately non-associative.
        e = Edited(int, lambda a, b: a + b + a * b * b, 0, verify=True)
        e.apply((1,))
        prior = e.stats
        with self.assertRaises(AssertionError):
            e.apply((1,) * 33)
        self.assertEqual(e.stats, prior)
        self.assertEqual(e.edit(0, 1, (5,)), 5)
        with self.assertRaises(AssertionError):
            Edited(int, add, 1, verify=True).apply((1,))

    def test_same_projection_stops_ancestor_work(self):
        e = Edited(lambda x: x % 2, add, 0, capacity=0)
        self.assertEqual(e.apply(tuple(range(2048))), 1024)
        prior = e.stats
        self.assertEqual(e.edit(77, 78, (379,)), 1024)
        self.assertEqual(e.stats.projected, prior.projected + 1)
        self.assertEqual(e.stats.merges, prior.merges)
        self.assertEqual(e.batch(((77, 78, (0,)), (77, 78, (379,)))), 1024)
        self.assertEqual(e.stats.projected, prior.projected + 1)
        self.assertEqual(e.stats.merges, prior.merges)
        self.assertEqual(e.edit(78, 80, (79, 78)), 1024)
        self.assertLess(e.stats.merges - prior.merges, 32)
        self.assertEqual(e.edit(78, 79, (0,)), 1023)

    def test_projection_cache_and_broad_change_policy(self):
        e = Edited(int, add, 0, strategy="reuse", capacity=3)
        self.assertEqual(e.apply((1, 2, 1, 2, 3)), 9)
        self.assertEqual((e.stats.projected, e.stats.hits, e.stats.entries), (3, 2, 3))
        self.assertEqual(e.batch(((0, 5, ()), (0, 0, (1, 2, 3)))), 6)
        self.assertEqual((e.stats.projected, e.stats.hits), (3, 5))
        self.assertEqual(e.edit(1, 2, (4,)), 8)
        self.assertEqual(e.edit(2, 3, (1,)), 6)
        self.assertEqual((e.stats.projected, e.stats.entries), (5, 3))
        e.clear()
        self.assertEqual(e.stats.entries, 0)

        fresh = Edited(int, add, 0, strategy="auto", capacity=4)
        fresh.apply(tuple(range(100)))
        self.assertEqual(fresh.stats.entries, 0)
        fresh.edit(0, 1, (700,))
        fresh.edit(1, 2, (700,))
        self.assertEqual((fresh.stats.projected, fresh.stats.hits), (101, 1))

    def test_work_for_sparse_replacements(self):
        n = 65536
        e = Edited(lambda x: x * x, add, 0, capacity=0)
        data = list(range(n))
        score = sum(x * x for x in data)
        self.assertEqual(e.apply(tuple(data)), score)
        for i in range(100):
            p = (i * 997) % n
            new = n + i
            score += new * new - data[p] * data[p]
            data[p] = new
            self.assertEqual(e.edit(p, p + 1, (new,)), score)
        s = e.stats
        self.assertEqual((s.projected, s.direct_items, s.hits), (n + 100, n * 101, 0))
        self.assertLessEqual(s.merges, n - 1 + 100 * 42)
        self.assertEqual(e.apply(tuple(data)), score)
        self.assertEqual(e.stats.strategy, "replay")

    def test_random_mixed_stream(self):
        rng = Random(12161)
        docs = (0, 1, 2)
        settings = (("direct", 0, False), ("reuse", 0, True), ("auto", 3, False),
                    ("reuse", 16, False), ("auto", 4096, True))
        engines = [(Edited(affine, chain, (1, 0), capacity=c, strategy=mode, verify=v), c)
                   for mode, c, v in settings]
        for e, _ in engines:
            e.apply(docs)
        for i in range(170):
            commands = []
            for _ in range(rng.randrange(1, 5)):
                a = rng.choice((0, len(docs), rng.randrange(len(docs) + 1)))
                b = min(len(docs), a + rng.choice((0, 1, 15, 16, 32, 33, 85)))
                width = rng.choice((0, 1, 15, 16, 31, 32, 33, 75))
                if len(docs) > 500:
                    a, b = 2, 224
                replacement = tuple(rng.randrange(100) for _ in range(width))
                docs = docs[:a] + replacement + docs[b:]
                commands.append((a, b, replacement))
            for e, capacity in engines:
                if not i % 4:
                    answer = e.apply(docs)
                elif len(commands) == 1:
                    answer = e.edit(*commands[0])
                else:
                    answer = e.batch(tuple(commands))
                self.assertEqual(answer, reference(docs))
                s = e.stats
                self.assertEqual(s.length, len(docs))
                self.assertEqual(s.direct_items, s.reused + s.projected + s.hits)
                self.assertLessEqual(s.entries, capacity)


if __name__ == "__main__":
    unittest.main()
