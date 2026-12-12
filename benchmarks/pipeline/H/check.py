"""Synthetic contract checks. No application or candidate modules are needed."""

import json
import unittest

from audit import exercise, validate


def blank(m=30, n=200, t=32, f=100):
    names = tuple(f"k{i:03}" for i in range(t))
    return (0,) * m, ((int, ()),) * n, (m + n - 1,) * t, names, [{} for _ in range(f)]


def example():
    initial, nodes, _, _, frames = blank()
    initial = ('a"\n\\é', 0, None, 7) + initial[4:]
    nodes = ((lambda: None, ()), (lambda x: x, (0,)),
             (lambda a, b, c: a - b + c, (1, 3, 1))) + nodes[3:]
    targets = (30, 31, 32, 31) + (2,) * 28
    names = ("\U0001f600", "\\", "\ue000", '"') + tuple(f"A{i:02}" for i in reversed(range(28)))
    shared = {1: 1, 3: 2}
    frames[1:6] = [shared, shared, {0: "\t"}, {0: initial[0], 1: 0, 3: 7}, {0: "\ud800"}]
    frames[-1] = {0: initial[0]}
    return initial, nodes, targets, names, frames


def literal(text, number):
    # The sorted order is quote, ASCII fillers, backslash, U+E000, U+1F600.
    fillers = b"".join(b'["A%02d",null],' % i for i in range(28))
    return (br'[["\"",' + text + b"]," + fillers + br'["\\",' + text + b"],"
            + br'["\ue000",' + number + br'],["\ud83d\ude00",null]]' + b"\n")


class Direct:
    def __init__(self, initial, names):
        self.inputs = list(initial)
        self.names = names

    def apply(self, edits):
        for i, x in edits.items():
            self.inputs[i] = x
        text, y, blank_value, z = self.inputs[:4]
        results = (None, text, 2 * y - z, text) + (blank_value,) * 28
        pairs = sorted(zip(self.names, results))
        return json.dumps(pairs, separators=(",", ":")).encode("ascii") + b"\n"


class OracleTests(unittest.TestCase):
    def test_wire_and_full_history(self):
        case = example()
        original = br'"a\"\n\\\u00e9"'
        a, b = literal(original, b"-7"), literal(original, b"0")
        expected = [a, b, b, literal(br'"\t"', b"0"), a] + [literal(br'"\ud800"', b"-7")] * 94 + [a]
        reference = validate(case)
        actual = exercise(case, Direct)
        self.assertIs(case[-1][1], case[-1][2])
        self.assertEqual(list(case[-1][1].items()), [(1, 1), (3, 2)])
        case[-1][1].clear()
        case[-1].clear()
        for replies in (reference, actual):
            self.assertIs(type(replies), list)
            self.assertTrue(all(type(wire) is bytes for wire in replies))
            self.assertEqual(replies, expected)

    def test_distinct_names_with_identical_escapes(self):
        initial, nodes, targets, names, frames = blank()
        initial = (11, 22, 33) + initial[3:]
        names = ("\U00010000", "\ue000", "\ud800\udc00") + names[3:]
        targets = (0, 1, 2) + targets[3:]
        suffix = br'["\ud800\udc00",33],["\ue000",22],["\ud800\udc00",11]]' + b"\n"
        for wire in validate((initial, nodes, targets, names, frames)):
            self.assertTrue(wire.endswith(suffix))

    def test_node_calls(self):
        log = []

        class Weighted:
            __hash__ = None

            def __eq__(self, other):
                raise AssertionError("callback compared")

            def __bool__(self):
                raise AssertionError("callback truth tested")

            def __call__(self, *xs):
                log.append(xs)
                return sum(i * x for i, x in enumerate(xs, 1))

        initial, nodes, _, names, frames = blank()
        fn = Weighted()
        parents = ((), (1, 0, 1), (30, 31), (31, 0), (32, 33), (1,))
        nodes = tuple((fn, p) for p in parents) + nodes[len(parents):]
        frames[1:3] = [{0: 2, 1: 9}, {1: 9}]
        replies = validate(((8, 3) + initial[2:], nodes, (34,) * 32, names, frames))
        self.assertEqual(len(log), 6 * len(frames))
        for t, wire in enumerate(replies):
            x, y = (2, 9) if t else (8, 3)
            a = 4 * y + 2 * x
            trace = [(), (y, x, y), (0, a), (a, x), (2 * a, a + 2 * x), (y,)]
            self.assertEqual(log[t * 6:t * 6 + 6], trace)
            self.assertEqual(json.loads(wire), [[k, 16 * y + 12 * x] for k in names])

    def test_size_boundaries_and_chain(self):
        for sizes in [(30, 150, 32, 160), (30, 200, 32, 100),
                      (1200, 1600, 180, 100), (1200, 2285, 180, 70)]:
            m, n, t, f = sizes
            initial, nodes, targets, names, frames = blank(*sizes)
            if n == 2285:
                def inc(x):
                    return x + 1

                nodes = tuple((inc, (m + j - 1,)) for j in range(n))
            replies = validate((initial, nodes, targets, names, frames))
            self.assertEqual(len(replies), f)
            self.assertEqual(json.loads(replies[-1]), [[k, n if n == 2285 else 0] for k in names])
        for changes in [dict(m=29), dict(m=1201), dict(t=31), dict(t=181),
                        dict(n=149, f=160), dict(n=2601, f=70), dict(n=300, f=69),
                        dict(n=150, f=161), dict(n=199), dict(n=1601), dict(n=2286, f=70)]:
            self.assertRaises(ValueError, validate, blank(**changes))

    def test_shapes_and_names(self):
        class Tuple(tuple):
            pass

        class Edit(dict):
            pass

        class Name(str):
            pass

        case = blank()
        i, n, t, s, f = case
        self.assertRaises(TypeError, validate, list(case))
        self.assertRaises(TypeError, validate, Tuple(case))
        self.assertRaises(ValueError, validate, case[:-1])
        self.assertRaises(ValueError, validate, case + (None,))
        for k in range(4):
            for bad in (list(case[k]), Tuple(case[k])):
                self.assertRaises(TypeError, validate, case[:k] + (bad,) + case[k + 1:])
        for entry in ([int, ()], (None, ()), (int, []), (int, Tuple(())), Tuple((int, ()))):
            self.assertRaises(TypeError, validate, (i, (entry,) + n[1:], t, s, f))
        for entry in ((), (int,), (int, (), 1)):
            self.assertRaises(ValueError, validate, (i, (entry,) + n[1:], t, s, f))
        for frames in (tuple(f), [Edit()] + f[1:], f[:1] + [Edit()] + f[2:], [[]] + f[1:]):
            self.assertRaises(TypeError, validate, (i, n, t, s, frames))
        self.assertRaises(ValueError, validate, (i, n, t, s, [{0: 0}] + f[1:]))
        for name in (None, 0, b"k", Name("k")):
            self.assertRaises(TypeError, validate, (i, n, t, (name,) + s[1:], f))
        for names in (s[:-1], s + ("extra",), (s[-1],) + s[1:]):
            self.assertRaises(ValueError, validate, (i, n, t, names, f))

    def test_exact_indices(self):
        class Index(int):
            pass

        i, n, t, s, f = blank()
        for bad in (True, False, 0.0, None, "0", Index(0), -1, 10**50):
            error = ValueError if type(bad) is int else TypeError
            self.assertRaises(error, validate, (i, ((int, (bad,)),) + n[1:], t, s, f))
            self.assertRaises(error, validate, (i, n, (bad,) + t[1:], s, f))
            self.assertRaises(error, validate, (i, n, t, s, [{}, {bad: 0}] + f[2:]))
        for bad in (30, 31):
            self.assertRaises(ValueError, validate, (i, ((int, (bad,)),) + n[1:], t, s, f))
        self.assertRaises(ValueError, validate, (i, n, (230,) + t[1:], s, f))
        self.assertRaises(ValueError, validate, (i, n, t, s, [{}, {30: 1}] + f[2:]))

    def test_input_edit_and_intermediate_types(self):
        class Number(int):
            pass

        class Text(str):
            pass

        i, n, t, s, f = blank()
        limit = 10**18
        for x in (True, False, 0.0, float("nan"), b"", [], {}, (), Text("x"), Number(1),
                  -limit - 1, limit + 1):
            error = ValueError if type(x) is int else TypeError
            self.assertRaises(error, validate, ((x,) + i[1:], n, t, s, f))
            self.assertRaises(error, validate, (i, n, t, s, [{}, {0: x}] + f[2:]))
            unused = (lambda flag: x if flag else 0, (0,))
            self.assertRaises(error, validate, (i, (unused,) + n[1:], t, s, [{}, {0: 1}] + f[2:]))
        frames = [{}, {0: limit}, {0: None}, {0: ""}, {0: 0}] + f[5:]
        nodes = ((lambda x: x, (0,)),) + n[1:]
        got = validate(((-limit,) + i[1:], nodes, (30, 0) * 16, s, frames))
        for reply, value in zip(got, (-limit, limit, None, "", 0)):
            self.assertEqual(json.loads(reply), [[name, value] for name in s])
        with self.assertRaisesRegex(ValueError, "frame 0 node 30") as failure:
            validate((i, ((len, ()),) + n[1:], t, s, f))
        self.assertIsInstance(failure.exception.__cause__, TypeError)


class DirectTests(unittest.TestCase):
    def test_complete_validation_before_construction(self):
        def unexpected(initial, names):
            raise AssertionError("factory called despite a malformed edit")

        case = example()
        case[-1][-1] = {0: b""}
        self.assertRaises(TypeError, exercise, case, unexpected)

    def test_last_frame_difference(self):
        class LateMismatch(Direct):
            def apply(self, edits):
                restoring = self.inputs[0] == "\ud800" and 0 in edits
                wire = super().apply(edits)
                return wire[:-1] if restoring else wire

        self.assertRaisesRegex(AssertionError, "frame 99 differs at byte", exercise,
                               example(), LateMismatch)

    def test_wrong_bytes_or_type(self):
        class Subclass(bytes):
            pass

        class Wrong(Direct):
            def apply(self, edits):
                wire = super().apply(edits)
                return damage(wire)

        for damage in (bytearray, memoryview, Subclass, bytes.decode, lambda w: w[:-1],
                       lambda w: w + b"\n", lambda w: w.replace(b",", b", ")):
            self.assertRaisesRegex(AssertionError, "frame 0", exercise, example(), Wrong)

    def test_stale_frame_and_raised_error(self):
        class Stale(Direct):
            def apply(self, edits):
                return super().apply({})

        class Broken(Direct):
            def apply(self, edits):
                raise RuntimeError

        self.assertRaisesRegex(AssertionError, "frame 1", exercise, example(), Stale)
        with self.assertRaisesRegex(AssertionError, "frame 0") as failure:
            exercise(example(), Broken)
        self.assertIsInstance(failure.exception.__cause__, RuntimeError)
        self.assertRaises(TypeError, exercise, example(), None)

    def test_mutation_and_aliases(self):
        class Mutates(Direct):
            def apply(self, edits):
                wire = super().apply(edits)
                if edits:
                    change(edits)
                return wire

        def reorder(edits):
            edits[1] = edits.pop(1)

        def alias_key(edits):
            edits.clear()
            edits.update({True: 1, 3: 2})

        for change in (dict.clear, reorder, alias_key, lambda e: e.update({1: True})):
            case = example()
            self.assertRaisesRegex(AssertionError, "modified.*frame 1", exercise, case, Mutates)
            self.assertEqual(list(case[-1][1].items()), [(1, 1), (3, 2)])
            self.assertIs(type(next(iter(case[-1][1]))), int)
            self.assertIs(type(case[-1][1][1]), int)

    def test_delayed_write(self):
        class Late(Direct):
            def apply(self, edits):
                if hasattr(self, "previous"):
                    self.previous.clear()
                self.previous = edits
                return super().apply(edits)

        self.assertRaisesRegex(AssertionError, "modified.*frame 1", exercise, example(), Late)


if __name__ == "__main__":
    unittest.main()
