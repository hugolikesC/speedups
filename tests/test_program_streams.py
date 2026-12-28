"""Differential tests for ordered programs across changing dependencies and plans."""
from __future__ import annotations

from random import Random
from struct import pack, unpack
import unittest

from speedups.accelerator import Accelerator


def signature(value):
    """Independent type- and bit-exact comparison, including nested NaN values."""
    kind = type(value)
    if kind is tuple:
        return "tuple", tuple(map(signature, value))
    if kind is float:
        return "float", pack("<d", value)
    if kind is complex:
        return "complex", pack("<dd", value.real, value.imag)
    if kind in (int, str, bytes, bool, type(None)):
        return kind.__name__, value
    raise AssertionError("unexpected result type")


def flat(fields):
    return {k: signature(v) for k, v in fields.items()}


def leaders(scores, k):
    return tuple(i for _, i in sorted((-x, i) for i, x in enumerate(scores))[:k])


def nan(bits):
    return unpack("<d", bits.to_bytes(8, "little"))[0]


VALUES = (None, 0, False, 1, True, -0.0, 0.0, 1.0, -1.0, float("inf"),
          nan(0x7FF8000000000001), nan(0xFFF8000000000001), nan(0x7FF8000000000002),
          complex(0.0, -0.0), complex(-0.0, 0.0), "x", b"x", "", b"", "\ud800",
          (b"x", (1, False, -0.0)), ("x", (1.0, 0, 0.0)), 1 << 351, -1 << 351)


def choose(i, read):
    try:
        active = read("g" + str(i))
    except KeyError:
        active = False
    return read(("x" if active else "y") + str(i))


def fields(n):
    return {c + str(i): i % 4 for i in range(n) for c in "xy"}


class ProgramStreamTests(unittest.TestCase):
    def test_typed_inputs_and_nested_field_changes(self):
        for strategy in ("direct", "reuse", "auto"):
            for verifying in (False, True):
                engine = Accelerator(strategy=strategy, verify=verifying)
                identify = engine.map(signature)
                for row in ((1,), (b"x",), ("x", b"x"), VALUES, VALUES[::-1] * 8):
                    self.assertEqual(identify(row), tuple(map(signature, row)))
                p = engine.watch(lambda _, read: read("v"), {"v": "x"}).then(signature)
                rows = (0,) * 9
                for value in (b"x", *VALUES, *VALUES[::-1]):
                    expected = signature(value)
                    self.assertEqual(p(rows, {"v": value}), (expected,) * len(rows))
                    self.assertEqual(signature(p.fields["v"]), expected)
                    self.assertEqual(p(rows), (expected,) * len(rows))

    def test_aliases_branch_switch_and_equal_rank(self):
        # The update changes the chosen branch but leaves its current score
        # undisturbed. The next update to that branch must still be observed.
        for k in (None, 1, 3, 7):
            initial = fields(12)
            p = Accelerator(strategy="reuse", capacity=12).watch(choose, initial)
            if k is not None:
                p = p.top(k)
            state, items = initial.copy(), (0, 3, 2, 0, 1, 3, 0)
            saved = []
            for change, invalid in (({}, 0), ({"g0": True}, 1), ({"y0": 90}, 0),
                                    ({"x0": 1 << 900}, 1), ({"g0": False, "x0": 0}, 1),
                                    ({"x0": 99}, 0), ({"y0": -1 << 900}, 1)):
                state.update(change)
                scores = tuple(choose(i, state.__getitem__) for i in items)
                expected = leaders(scores, k) if k else scores
                actual = p(items, change)
                self.assertEqual(actual, expected)
                self.assertEqual(p.stats.invalidated, invalid)
                self.assertEqual(p.stats.dependencies, 8)
                saved.append((actual, expected))
            for reply, expected in saved:
                self.assertEqual(reply, expected)

    def test_retention_and_offscreen_invalidation(self):
        p = Accelerator(strategy="reuse", capacity=6).watch(choose, fields(12))
        self.assertEqual(p((0, 1, 2, 3)), (0, 1, 2, 3))
        self.assertEqual(p((2, 3, 4, 5)), (2, 3, 0, 1))
        self.assertEqual(p.stats.entries, 6)
        items = (2, 3, 4, 6)
        self.assertEqual(p(items), (2, 3, 0, 2))
        self.assertEqual((p.stats.entries, p.stats.dependencies), (4, 8))
        self.assertEqual(p(items, {"y0": 90, "g5": True}), (2, 3, 0, 2))
        self.assertEqual((p.stats.invalidated, p.stats.evaluations), (0, 0))
        self.assertEqual(p((0, 2, 3)), (90, 2, 3))
        self.assertEqual(p((0, 2, 3), {"y6": 16}), (90, 2, 3))
        self.assertEqual((p.stats.invalidated, p.stats.evaluations), (1, 0))
        self.assertEqual(p((6, 0, 6)), (16, 90, 16))

    def test_cold_to_tracked_with_a_repeated_batch(self):
        initial = fields(24)
        for ranking in (False, True):
            p = Accelerator(capacity=8).watch(choose, initial)
            if ranking:
                p = p.top(3)
            a, b = tuple(range(8)), tuple(range(8, 16))
            state = initial.copy()
            for items, changes, route in (
                (a, {}, "reuse"), (b, {}, "direct"), (b, {}, "replay"),
                (b, {"y9": 60}, "reuse"), (b, {"y9": 70}, "patch"),
                (b, {"g9": True}, "patch"), (b, {"y9": 77}, "replay"),
                (b, {"x9": -1}, "patch"),
            ):
                state.update(changes)
                scores = tuple(choose(i, state.__getitem__) for i in items)
                self.assertEqual(p(items, changes), leaders(scores, 3) if ranking else scores)
                self.assertEqual(p.stats.strategy, route)

    def test_periodic_lookup_and_capacity_edges(self):
        for period in (1, 3, 32, 64, 65):
            block = tuple(range(period))
            n = max(4, (128 + period - 1) // period)
            exact = block * n
            near = exact[:-1] + (99,)
            for capacity in (0, period, len(exact) - 1, len(exact)):
                p = Accelerator(capacity=capacity).map(lambda i: i * i).then(lambda i: 1 - i)
                for items in (exact, near, near[:-1], exact, exact[::-1], (), exact):
                    self.assertEqual(p(items), tuple(1 - i * i for i in items))
                    self.assertLessEqual(p.stats.entries, capacity)

    def test_dense_changes_and_empty_updates(self):
        initial = fields(12)
        p = Accelerator(capacity=8).watch(choose, initial)
        items = (0, 3, 0, 3, 1, 2, 1, 2)
        change = {"y" + str(i): 80 - i for i in range(12)}
        self.assertEqual(p(items, change), tuple(80 - i for i in items))
        self.assertEqual((p.stats.strategy, p.stats.evaluations), ("batch", 4))
        self.assertEqual(p(items, {"y0": 91}), (91, 77, 91, 77, 79, 78, 79, 78))
        self.assertEqual(p.stats.strategy, "reuse")
        self.assertEqual(p((), {"y0": 11, "g3": True}), ())
        self.assertEqual(p(items), (11, 3, 11, 3, 79, 78, 79, 78))

    def test_late_failures_preserve_committed_fields(self):
        def invalid(value):
            if value == -99:
                raise ArithmeticError("rejected update")
            return False if value == -77 else value

        items = (0, 1, 2, 3, 4, 5)
        for mode in ("direct", "auto", "reuse"):
            p = Accelerator(strategy=mode).watch(choose, fields(10)).then(invalid).top(2)
            first = p(items)
            saved = p(items, {"y4": 19})
            self.assertEqual((first, saved), ((3, 2), (4, 3)))
            committed = p.fields
            for bad, error in ((-99, ArithmeticError), (-77, TypeError), ([], TypeError)):
                with self.assertRaises(error):
                    p(items, {"y0": 100, "y5": bad})
                self.assertEqual(p.fields, committed)
                self.assertEqual(p(items), saved)
            self.assertEqual(p(items, {"y1": 88}), (1, 4))
            self.assertEqual((first, saved), ((3, 2), (4, 3)))

    def test_derived_streams_start_at_the_point_of_derivation(self):
        initial = fields(6)
        p = Accelerator().watch(choose, initial)
        initial["y1"] = 99
        self.assertEqual(p((1,)), (1,))
        p((1,), {"y1": 6})
        q = p.then(lambda x: 2 * x)
        p.fields["y1"] = -9
        p((1,), {"y1": 30})
        self.assertEqual(q((1,)), (12,))
        self.assertEqual(q((1,), {"y1": 24}), (48,))
        q.clear()
        self.assertEqual(q((1,)), (48,))
        q.reset()
        self.assertEqual(q((1,)), (12,))
        p.reset()
        self.assertEqual(p((1,)), (1,))

    def test_stop_iteration_does_not_end_the_batch_stream(self):
        def risky(i):
            if i == 3:
                raise StopIteration
            return i

        streams = ((1, 2), (0, 1, 3), (4, 5))
        for mode in ("auto", "direct", "reuse"):
            engine = Accelerator(strategy=mode)
            for p in (engine.map(risky), engine.map(int).then(risky)):
                with self.assertRaises(RuntimeError):
                    list(map(p, streams))
                self.assertEqual(p((4, 5)), (4, 5))
        engine = Accelerator(strategy="reuse")
        for p in (engine.map(int, key=risky), engine.map(int).then(int, key=risky)):
            with self.assertRaises(RuntimeError):
                list(map(p, streams))
            self.assertEqual(p((1, 2)), (1, 2))

    def test_verify_detects_a_broken_key_and_rolls_back(self):
        # Deliberately violate key equivalence after a change. Verification
        # must catch the disagreement before publishing the new fields.
        p = Accelerator(strategy="reuse", verify=True).watch(
            lambda name, read: read(name), {"a": 3, "b": 3}, key=lambda name: 0)
        self.assertEqual(p(("a", "b")), (3, 3))
        with self.assertRaises(AssertionError):
            p(("a", "b"), {"a": 4})
        self.assertEqual(p.fields, {"a": 3, "b": 3})
        self.assertEqual(p(("a", "b")), (3, 3))

    def test_sparse_and_dense_rank_updates(self):
        n = 521
        initial = {str(i): i % 7 for i in range(n)}
        items = tuple(str(i % 300) for i in range(n))
        rng = Random(6419)
        changes = [{}]
        for size in (1, 7, 8, 9, 129, 130, 131, 173, 174, 299, 1, 2, 3, 4, 0):
            changes.append({str(i): rng.choice((0, i, 1 << 600, -1 << 610))
                            for i in rng.sample(range(300), size)})
        for k in (1, 5, 37, 258, n):
            p = Accelerator(strategy="reuse", capacity=n).watch(
                lambda name, read: read(name), initial).top(k)
            state = initial.copy()
            for updates in changes:
                prior = state.copy()
                state.update(updates)
                scores = tuple(state[name] for name in items)
                self.assertEqual(p(items, updates), leaders(scores, k))
                affected = sum(prior[x] != state[x] for x in updates)
                self.assertEqual(p.stats.invalidated, affected)

    def test_random_keyed_streams(self):
        # The second component only adds a redundant read. Every representative
        # of the same key agrees for every field assignment in the stream.
        def first(item, read):
            i, extra = item
            if extra:
                read("noise")
            return choose(i, read)

        def project(value):
            return value % 13

        def post(value):
            return (value % 13) ** 2

        initial = fields(19) | {"noise": 0}
        frames, items = [], ()
        rng = Random(39105)
        state = initial.copy()
        for i in range(150):
            if not i % 3:
                n = rng.choice((3, 6, 8, 9, 16, 17, 25))
                items = tuple(rng.randrange(19) for _ in range(n))
            changes = {rng.choice("xyg") + str(rng.randrange(19)): rng.choice((-1, 0, 1, 1 << 190))
                       for _ in range(rng.choice((0, 1, 2, 10, 22)))}
            if i % 7 == 1:
                changes["noise"] = i
            state.update(changes)
            rows = tuple((j, rng.randrange(2)) for j in items)
            answers = tuple(post(choose(j, state.__getitem__)) for j in items)
            frames.append((rows, changes, answers, state.copy()))
        for strategy in ("auto", "reuse", "direct"):
            for capacity in (0, 1, 8, 16, 25):
                p = Accelerator(strategy=strategy, capacity=capacity).watch(
                    first, initial, key=lambda row: row[0]).then(post, key=project)
                rank = p.top(3)
                for rows, edits, expected, fields_now in frames:
                    self.assertEqual(p(rows, edits), expected)
                    self.assertEqual(rank(rows, edits), leaders(expected, 3))
                    self.assertEqual(p.fields, fields_now)
                    self.assertLessEqual(p.stats.entries, capacity)
                    self.assertLessEqual(p.stats.dependencies, p.stats.entries * 3)


if __name__ == "__main__":
    unittest.main()
