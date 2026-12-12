"""Standalone checks for the graph replay oracle."""

import unittest
from random import Random

from audit import validate, validate_workload


def identity(x):
    return x


def affine(bias, weights):
    def evaluate(*xs):
        return (bias + sum(w * x for w, x in zip(weights, xs))) % 1009

    return evaluate


def sized(m=10, n=200, t=1, f=100):
    return (0,) * m, ((int, ()),) * n, (m + n - 1,) * t, [{} for _ in range(f)]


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

    def test_example_and_empty_graphs(self):
        case = (8, 3), ((max, (1, 0)), (lambda a: a + 4, (2,))), (3, 2, 0, 3), [{}, {0: 2}, {}]
        self.answers(validate(case), [(12, 8, 8, 12), (7, 3, 2, 7), (7, 3, 2, 7)])
        self.answers(validate(((), (), (), [{}, {}])), [(), ()])
        self.answers(validate(((), ((bytes, ()),), (0, 0), [{}])), [(b"", b"")])

    def test_types_replacements_and_snapshots(self):
        low, high = -(1 << 63), (1 << 63) - 1
        shared = {1: None, 0: "x"}
        frames = [{}, shared, {0: None}, {1: 0, 0: b""}, shared, {0: "\ud800"}]
        saved = list(frames)
        case = (b"x", low, high), ((identity, (0,)),), (3, 1, 2, 0), frames
        got = validate(case)
        self.assertEqual(len(frames), len(saved))
        for actual, before in zip(frames, saved):
            self.assertIs(actual, before)
        self.assertEqual(list(shared.items()), [(1, None), (0, "x")])
        self.assertEqual(frames, [{}, shared, {0: None}, {1: 0, 0: b""}, shared, {0: "\ud800"}])
        shared.clear()
        frames.clear()
        self.answers(got, [(x, y, high, x) for x, y in
                           [(b"x", low), ("x", None), (None, None),
                            (b"", 0), ("x", None), ("\ud800", None)]])

    def test_exact_calls(self):
        log = []

        class Join:
            __hash__ = None

            def __eq__(self, other):
                raise AssertionError("compared callbacks")

            def __bool__(self):
                raise AssertionError("tested callback truth")

            def __repr__(self):
                raise AssertionError("inspected callback")

            def __call__(self, *args):
                log.append(args)
                return "[" + "|".join(args) + "]"

        join = Join()
        nodes = tuple((join, p) for p in ((), (1, 0, 1), (0, 2), (4, 3), (1,)))
        frames = [{}, {1: "B", 0: "A"}, {0: "A"}, {}]
        expected, trace = [], []
        for x, y in [("a", "b"), ("A", "B"), ("A", "B"), ("A", "B")]:
            left, right = f"[{x}|[]]", f"[{y}|{x}|{y}]"
            both = f"[{left}|{right}]"
            expected.append((both, right, x, "[]", both, y))
            trace.extend([(), (y, x, y), (x, "[]"), (left, right), (y,)])
        for targets in [(5, 3, 0, 2, 5, 1), ()]:
            log.clear()
            got = validate((("a", "b"), nodes, targets, frames))
            self.answers(got, expected if targets else [()] * len(frames))
            self.assertEqual(log, trace)

    def test_deep_chain(self):
        def inc(x):
            return x + 1

        nodes = tuple((inc, (i,)) for i in range(3000))
        targets = (3000, 0, 1337, 3000)
        case = (4,), nodes, targets, [{}, {0: -7}, {}, {0: 4}]
        self.answers(validate(case), [tuple(x + t for t in targets) for x in (4, -7, -7, 4)])

    def test_wide_node(self):
        def pack(*digits):
            return bytes(digits)

        initial = tuple(range(256))
        nodes = ((pack, initial[::-1] * 4),)
        case = initial, nodes, (256,), [{}, {0: 255, 255: 0}]
        first = bytes(initial)[::-1]
        second = first[-1:] + first[1:-1] + first[:1]
        self.answers(validate(case), [(first * 4,), (second * 4,)])

    def test_symbolic_projection(self):
        # Expand affine nodes into coefficients of the original inputs and a constant.
        for seed in (1, 2):
            rng = Random(seed)
            m = 5
            cols = range(m + 1)
            vectors = [tuple(int(i == j) for j in cols) for i in range(m)]
            nodes = []
            for _ in range(60):
                parents = tuple(rng.randrange(len(vectors)) for _ in range(rng.randrange(7)))
                weights = tuple(rng.randrange(-9, 10) for _ in parents)
                bias = rng.randrange(1009)
                nodes.append((affine(bias, weights), parents))
                vector = [0] * m + [bias]
                for p, w in zip(parents, weights):
                    for j in cols:
                        vector[j] = (vector[j] + w * vectors[p][j]) % 1009
                vectors.append(vector)
            targets = tuple(reversed(range(len(vectors)))) + (0, m, 0)
            initial = tuple(rng.randrange(1009) for _ in range(m))
            frames = [{}] + [{i: rng.randrange(1009) for i in range(m) if rng.randrange(3) == 0}
                             for _ in range(40)]
            expected = []
            current = initial
            for edits in frames:
                current = tuple(edits.get(i, x) for i, x in enumerate(current))
                x = current + (1,)
                expected.append(tuple(sum(vectors[t][j] * x[j] for j in cols) % 1009
                                      for t in targets))
            self.answers(validate((initial, tuple(nodes), targets, frames)), expected)

    def test_shapes(self):
        class Pair(tuple):
            pass

        class Frames(list):
            pass

        class Edit(dict):
            pass

        case = (1,), ((identity, (0,)),), (1,), [{}]
        self.assertRaises(TypeError, validate, list(case))
        self.assertRaises(TypeError, validate, Pair(case))
        self.assertRaises(ValueError, validate, case[:3])
        self.assertRaises(ValueError, validate, case + (0,))
        for slot, choices in enumerate((
            ([1], Pair((1,))),
            (list(case[1]), Pair(case[1]), ([identity, (0,)],), (Pair((identity, (0,))),),
             ((None, ()),), ((identity, [0]),), ((identity, Pair((0,))),)),
            ([1], Pair((1,))),
            (({},), Frames([{}]), [Edit()], [{}, Edit()], [{}, []]),
        )):
            for bad in choices:
                self.assertRaises(TypeError, validate, case[:slot] + (bad,) + case[slot + 1:])
        for bad in ((), (identity,), (identity, (0,), 0)):
            self.assertRaises(ValueError, validate, ((1,), (bad,), (), [{}]))
        for frames in ([], [{0: 1}], [{0: 2}, {}]):
            self.assertRaises(ValueError, validate, case[:3] + (frames,))

    def test_indices(self):
        class Index(int):
            pass

        nodes = ((identity, (0,)), (identity, (1,)))
        for i in (None, "0", False, True, 0.0, Index(0), -1, 1 << 100, 1, 2, 3):
            error = ValueError if type(i) is int else TypeError
            if type(i) is not int or not 0 <= i < 1:
                self.assertRaises(error, validate, ((1,), ((identity, (i,)), nodes[1]), (), [{}]))
                self.assertRaises(error, validate, ((1,), nodes, (), [{}, {i: 0}]))
            if type(i) is not int or not 0 <= i < 3:
                self.assertRaises(error, validate, ((1,), nodes, (i,), [{}]))
        self.assertRaises(ValueError, validate, ((), ((identity, (0,)),), (), [{}]))

    def test_invalid_values(self):
        class Number(int):
            pass

        class Text(str):
            pass

        class Blob(bytes):
            pass

        for x in (True, False, 0.0, float("nan"), (), [], {}, bytearray(), Number(0),
                  Text("x"), Blob(b"x"), -(1 << 63) - 1, 1 << 63):
            error = ValueError if type(x) is int else TypeError
            self.assertRaises(error, validate, ((x,), (), (), [{}]))
            self.assertRaises(error, validate, ((0,), (), (), [{}, {0: x}]))
            nodes = ((lambda flag: x if flag else None, (0,)),)
            self.assertRaises(error, validate, ((0,), nodes, (), [{}, {0: 1}]))

    def test_callback_failure(self):
        with self.assertRaisesRegex(ValueError, "frame 0 node 1") as caught:
            validate(((1,), ((identity, ()),), (), [{}]))
        self.assertIsInstance(caught.exception.__cause__, TypeError)

    def test_workload_counts(self):
        for sizes in [(10, 200, 1, 100), (600, 3000, 160, 40), (10, 600, 1, 36), (10, 200, 1, 160)]:
            self.answers(validate_workload(sized(*sizes)), [(0,) * sizes[2]] * sizes[3])
        for args in [dict(m=9), dict(m=601), dict(n=199, f=120), dict(n=3001, f=36),
                     dict(t=0), dict(t=161), dict(n=600, f=35), dict(f=161),
                     dict(f=99), dict(n=3000, f=41)]:
            self.assertRaises(ValueError, validate_workload, sized(**args))

    def test_workload_payloads(self):
        initial, nodes, _, frames = sized()
        for payload in (b"x" * 4095, "\ud800" * 1365):
            case = (payload,) + initial[1:], nodes, (0,), frames
            self.answers(validate_workload(case), [(payload,)] * 100)
        for x in (b"x" * 4096, "x" * 4096, "\U0001f600" * 1024, "\ud800" * 1365 + "x"):
            self.answers(validate(((x,), (), (0,), [{}])), [(x,)])
            bad = ((lambda: x, ()),) + nodes[1:]
            for case in [((x,) + initial[1:], nodes, (1,), frames),
                         (initial, nodes, (1,), [{}, {0: x}] + frames[2:]),
                         (initial, bad, (1,), frames)]:
                self.assertRaises(ValueError, validate_workload, case)


if __name__ == "__main__":
    unittest.main()
