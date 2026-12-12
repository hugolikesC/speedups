"""Standalone synthetic tests of the request replay oracle."""

import unittest
from itertools import product

from audit import validate, validate_workload


def chain(q, read, ask):
    if q:
        ask(q - 1)
    return None


def low():
    frames = [({0: 7}, ())] + [({}, ()) for _ in range(49)]
    frames.extend(({}, (0,) * 200) for _ in range(10))
    return (0,) * 60, 150, lambda q, read, ask: read(0), frames


def high():
    frames = [({}, tuple(range(125))) for _ in range(160)]
    return (0,) * 800, 2000, lambda q, read, ask: q, frames


class ReplayTests(unittest.TestCase):
    def answers(self, got, expected):
        self.assertIs(type(got), list)
        self.assertEqual(len(got), len(expected))
        for row, want in zip(got, expected):
            self.assertIs(type(row), tuple)
            self.assertEqual(len(row), len(want))
            for a, b in zip(row, want):
                self.assertIs(type(a), type(b))
                self.assertEqual(a, b)

    def test_example_and_empty_samples(self):
        def compute(q, read, ask):
            if q == 0:
                return 2 * read(0)
            if q == 1:
                return read(1) + 1
            return ask(read(2))

        frames = [({}, (2,)), ({0: 6}, ()), ({2: 1}, (2, 0, 2)), ({2: 0}, (2,))]
        self.answers(validate(((2, 7, 0), 3, compute, frames)), [(4,), (), (8, 12, 8), (12,)])
        self.answers(validate(((), 0, compute, [])), [])
        self.answers(validate(((), 0, compute, [({}, ())])), [()])
        self.answers(validate(((0,), 0, compute, [({0: None}, ())])), [()])
        large = 10**12
        self.answers(validate(((), large, lambda q, r, a: q, [({}, (large - 1,))])),
                     [(large - 1,)])

    def test_branching_and_exact_execution_trace(self):
        calls = []

        class Route:
            __hash__ = None

            def __eq__(self, other):
                raise AssertionError("compared compute")

            def __bool__(self):
                raise AssertionError("truth-tested compute")

            def __call__(self, q, read, ask):
                calls.append(q)
                if q < 3:
                    return read(q)
                if q == 3:
                    return ask(1 if type(ask(0)) is bytes else 2)
                if q == 4:
                    return ask(0) if ask(3) is None else ask(3)
                if q == 5:
                    return int(type(ask(3)) is bytes)
                raise AssertionError("inactive question evaluated")

        a, b = (4, 3, 0, 1, 5), (4, 3, 0, 2, 5)
        roots = (4, 5, 3, 4)
        lo = -(10**18)
        cases = [
            ({}, roots, (lo, 0, lo, lo), a),
            ({2: b"x"}, roots, (lo, 0, lo, lo), a),
            ({0: "s"}, roots, (b"x", 1, b"x", b"x"), b),
            ({1: "x"}, (), (), ()),
            ({2: None}, roots, ("s", 0, None, "s"), b),
            ({0: b"s"}, roots, ("x", 0, "x", "x"), a),
            ({1: 0}, roots + (2,), (0, 0, 0, 0, None), a + (2,)),
            ({1: 0}, (3, 3), (0, 0), (3, 0, 1)),
        ]
        frames = [(edits, requests) for edits, requests, _, _ in cases]
        got = validate(((b"s", lo, None), 7, Route(), frames))
        self.answers(got, [reply for _, _, reply, _ in cases])
        self.assertEqual(calls, [q for _, _, _, ids in cases for q in ids])

    def test_first_edits_aliases_and_snapshots(self):
        def compute(q, read, ask):
            return read(q)

        edits = {1: 10**18, 0: b""}
        frames = [(edits, (1, 0)), ({0: ""}, ()), ({}, (0,)), (edits, (0, 1, 0))]
        got = validate(((None, 1), 2, compute, frames))
        self.assertIs(frames[0][0], edits)
        self.assertIs(frames[-1][0], edits)
        self.assertEqual(list(edits.items()), [(1, 10**18), (0, b"")])
        edits.clear()
        frames.clear()
        self.answers(got, [(10**18, b""), (), ("",), (b"", 10**18, b"")])

    def test_depth_order_and_early_stop(self):
        for roots in ((23,), (22, 23), tuple(range(24))):
            self.answers(validate(((), 25, chain, [({}, roots)])), [(None,) * len(roots)])
        for roots in ((24,), (23, 24), (24, 23), (11, 24), tuple(range(25))):
            self.assertRaisesRegex(ValueError, "24 calls", validate, ((), 25, chain, [({}, roots)]))

        visited = []

        def deep(q, read, ask):
            visited.append(q)
            return ask(q - 1) if q else None

        sample = ((), 10001, deep, [({}, (10000,))])
        self.assertRaisesRegex(ValueError, "24 calls", validate, sample)
        self.assertEqual(visited, list(range(10000, 9976, -1)))

    def test_longest_child_in_cached_answer(self):
        def fan(q, read, ask):
            if q == 23:
                for p in (0, 22, 0):
                    ask(p)
                return None
            return chain(q, read, ask)

        self.answers(validate(((), 25, fan, [({}, (23, 23))])), [(None, None)])
        sample = ((), 25, fan, [({}, (23, 24))])
        self.assertRaisesRegex(ValueError, "24 calls", validate, sample)

    def test_shared_suffix_and_changing_depth(self):
        def diamond(q, read, ask):
            if q == 24:
                for child in ((22, 23) if read(0) else (23, 22)):
                    ask(child)
                return 0
            return chain(q, read, ask)

        for order in (0, 1):
            self.assertRaisesRegex(ValueError, "24 calls", validate,
                                   ((order,), 25, diamond, [({}, (24,))]))

        def conditional(q, read, ask):
            if q and (q != 23 or read(0)):
                ask(q - 1)
            return 0

        frames = [({}, (23,)), ({0: 0}, (24,)), ({0: 1}, (23,)), ({0: 0}, (24,))]
        self.answers(validate(((1,), 25, conditional, frames)), [(0,)] * 4)
        frames.append(({0: 1}, (23, 24)))
        self.assertRaisesRegex(ValueError, "frame 4.*24 calls", validate,
                               ((1,), 25, conditional, frames))

    def test_bottom_up_expansion(self):
        # Every fifth question can skip two levels based on another answer.
        def compute(q, read, ask):
            if q == 0:
                return read(0)
            if q % 5:
                return (ask(q - 1) + q + read(1)) % 17
            a = ask(q - 3 if ask(0) != read(q // 5) else q - 1)
            return (3 * a + ask(q - 5) + q) % 17

        orders = ((29, 23, 20, 29), (23, 20, 29, 29), tuple(range(30)),
                  tuple(reversed(range(30))), (23,), (27, 7, 29, 14), (24, 0, 24), ())
        frames, expected = [], []
        previous = (0,) * 6
        for x in product((0, 1), repeat=6):
            # Compute all 30 formulas independently in ascending order.
            values, heights = [x[0]], [1]
            for i in range(1, 30):
                if i % 5:
                    value = values[-1] + i + x[1]
                    parents = (i - 1,)
                else:
                    p = i - 1 - 2 * (x[0] ^ x[i // 5])
                    value = 3 * values[p] + values[i - 5] + i
                    parents = (0, p, i - 5)
                values.append(value % 17)
                heights.append(1 + max(heights[k] for k in parents))
            for roots in orders:
                sample = x, 30, compute, [({}, roots)]
                if any(heights[r] > 24 for r in roots):
                    self.assertRaisesRegex(ValueError, "24 calls", validate, sample)
                else:
                    self.answers(validate(sample), [tuple(values[r] for r in roots)])
            valid = tuple(r for r in reversed(range(30)) if heights[r] <= 24)
            frames.append(({i: v for i, v in enumerate(x) if v != previous[i]}, valid))
            expected.append(tuple(values[r] for r in valid))
            previous = x
        self.answers(validate(((0,) * 6, 30, compute, frames)), expected)

    def test_shapes(self):
        class Pair(tuple):
            pass

        class Edit(dict):
            pass

        sample = (1,), 1, chain, [({}, (0,))]
        self.assertRaises(TypeError, validate, list(sample))
        self.assertRaises(TypeError, validate, Pair(sample))
        self.assertRaises(ValueError, validate, sample[:3])
        self.assertRaises(ValueError, validate, sample + (1,))
        for bad in [([0], 1, chain, []), (Pair(()), 1, chain, []), ((), 1, chain, ()),
                    ((), True, chain, []), ((), 0.0, chain, []), ((), 0, None, [])]:
            self.assertRaises(TypeError, validate, bad)
        self.assertRaises(ValueError, validate, ((), -1, chain, []))
        for frame in ([{}, ()], Pair(({}, ())), (Edit(), ()), ({}, []), ({}, Pair(()))):
            self.assertRaises(TypeError, validate, ((), 1, chain, [frame]))
        for frame in ((), ({},), ({}, (), ())):
            self.assertRaises(ValueError, validate, ((), 1, chain, [frame]))

    def test_indices_before_lookup(self):
        class Index(int):
            pass

        for bad in (False, True, 0.0, None, "0", Index(1), -1, 2, 10**30):
            error = ValueError if type(bad) is int else TypeError
            read_bad = lambda q, read, ask: read(bad)
            ask_bad = lambda q, read, ask: ask(bad) if q == 2 else 0
            self.assertRaises(error, validate, ((0, 1), 2, chain, [({bad: 0}, ())]))
            self.assertRaises(error, validate, ((), 2, chain, [({}, (0, 1, bad))]))
            self.assertRaises(error, validate, ((0, 1), 1, read_bad, [({}, (0,))]))
            self.assertRaises(error, validate, ((), 3, ask_bad, [({}, (0, 1, 2))]))
        forward = lambda q, read, ask: ask(2) if q == 1 else None
        self.assertRaises(ValueError, validate, ((), 3, forward, [({}, (2, 1))]))

    def test_exact_values_and_discarded_results(self):
        class Number(int):
            pass

        class Text(str):
            pass

        class Data(bytes):
            pass

        for x in (True, False, 0.0, float("nan"), [], {}, (), bytearray(), Number(1),
                  Text("x"), Data(b"x"), -(10**18) - 1, 10**18 + 1):
            error = ValueError if type(x) is int else TypeError
            self.assertRaises(error, validate, ((x,), 0, chain, []))
            self.assertRaises(error, validate, ((0,), 0, chain, [({0: x}, ())]))

            def discard(q, read, ask):
                if q:
                    ask(0)
                    return None
                return x

            self.assertRaises(error, validate, ((), 2, discard, [({}, (1,))]))

    def test_failed_calls(self):
        def suppressed(q, read, ask):
            try:
                ask(q) if q else read(-1)
            except ValueError:
                pass
            return 1

        for q in (0, 1):
            sample = ((), 2, suppressed, [({}, (q,))])
            self.assertRaisesRegex(ValueError, "suppressed", validate, sample)
        self.assertRaisesRegex(ValueError, "compute failed", validate, ((), 1, len, [({}, (0,))]))


class WorkloadTests(unittest.TestCase):
    def test_inclusive_counts(self):
        self.assertEqual(validate_workload(low()), [()] * 50 + [(7,) * 200] * 10)
        self.assertEqual(validate_workload(high()), [tuple(range(125))] * 160)
        for factory, m, c in ((low, 59, 149), (high, 801, 2001)):
            initial, count, compute, frames = factory()
            self.assertRaises(ValueError, validate_workload, ((0,) * m, count, compute, frames))
            self.assertRaises(ValueError, validate_workload, (initial, c, compute, frames))
            wrong = frames[1:] if factory is low else frames + [({}, ())]
            self.assertRaises(ValueError, validate_workload, (initial, count, compute, wrong))
        for factory, last in ((low, 199), (low, 201), (high, 126)):
            sample = factory()
            sample[-1][-1] = ({}, (0,) * last)
            self.assertRaises(ValueError, validate_workload, sample)
        self.assertEqual(validate(((), 1, chain, [({}, (0,) * 20001)])), [(None,) * 20001])

    def test_payloads(self):
        initial, count, _, frames = low()
        for x in (b"x" * 2048, "\U0001f600" * 2048):
            result = validate_workload((initial, count, lambda q, r, a: x, frames))
            self.assertEqual(result[-1][0], x)
            oversized = x + x[:1]
            self.assertEqual(validate(((oversized,), 1, lambda q, r, a: r(0), [({}, (0,))])),
                             [(oversized,)])
            self.assertRaises(ValueError, validate_workload,
                              ((oversized,) + initial[1:], count, chain, frames))
            self.assertRaises(ValueError, validate_workload,
                              (initial, count, chain, [({1: oversized}, ())] + frames[1:]))
            self.assertRaises(ValueError, validate_workload,
                              (initial, count, lambda q, r, a: oversized, frames))

            def hidden(q, read, ask):
                if q:
                    ask(0)
                    return 0
                return oversized

            indirect = [(edits, (1,) * len(roots)) for edits, roots in frames]
            self.assertRaises(ValueError, validate_workload, (initial, count, hidden, indirect))

    def test_wide_sharing_above_advisory_goal(self):
        calls = 0

        def compute(q, read, ask):
            nonlocal calls
            calls += 1
            if q == 1999:
                return sum(ask(p) for p in range(q))
            return 1

        frames = [({}, (1999,) * 33) for _ in range(61)]
        got = validate_workload(((0,) * 60, 2000, compute, frames))
        self.assertEqual(got, [(1999,) * 33] * 61)
        self.assertEqual(calls, 122000)


if __name__ == "__main__":
    unittest.main()
