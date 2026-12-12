"""Synthetic conformance tests for the scalar-report validator."""

import json
import unittest
from random import Random

from audit import validate


def literal(names, values):
    rows = sorted(zip(names, values))
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            + "\n").encode("ascii")


def scalar(value):
    if value is None:
        return b"null"
    if type(value) is int:
        return str(value).encode("ascii")
    return json.encoder.encode_basestring_ascii(value).encode("ascii")


class FixtureWriter:
    """Independent positive control. Format each field in pre-sorted column order."""

    def __init__(self, names):
        order = sorted(range(len(names)), key=names.__getitem__)
        self.fields = tuple((i, b"[" + scalar(names[i]) + b",") for i in order)

    def encode(self, values):
        parts = (head + scalar(values[i]) + b"]" for i, head in self.fields)
        return b"[" + b",".join(parts) + b"]\n"


def small(n=25, f=40):
    names = tuple(f"k{i}" for i in reversed(range(n)))
    frames = [tuple(range(n)) for _ in range(f)]
    return names, frames, FixtureWriter


def unusual():
    names = ("\U00010000", "\\", "\ue000", '"', "\ud800\udc00", "A")
    base = ("null", None, 0, -7, "0", '"\\\né')
    changed = (None, "null", "0", 10**18, 0, "\ud800\t\0")
    return names, [base, changed, changed] + [base] * 164, FixtureWriter


def near_limit(delta):
    # Two-digit labels. Each ordinary line has 65,214 escaped content bytes
    # plus 32 * 9 bytes for pair syntax and labels, 31 commas, brackets and LF.
    names = tuple(f"{i:02}" for i in range(32))
    prefix = ("x" * 2038,) * 31
    tail = "é" * 339  # 2,034 ASCII bytes after escaping
    normal = prefix + (tail + "xx",)
    last = prefix + (tail + "x" * (2 + delta),)
    return names, [normal] * 63 + [last], FixtureWriter


class ReferenceTests(unittest.TestCase):
    def test_literal_and_replay_order(self):
        names, frames, _ = unusual()
        # The surrogate pair and the non-BMP character escape identically,
        # but sort on opposite sides of U+E000 in the original strings.
        wire = (br'[["\"",-7],["A","\"\\\n\u00e9"],["\\",null],'
                br'["\ud800\udc00","0"],["\ue000",0],["\ud800\udc00","null"]]' + b"\n")
        events = []

        class Recording(FixtureWriter):
            __hash__ = None

            def __eq__(self, other):
                raise AssertionError("writer compared by equality")

            def __init__(self, labels):
                events.append(("open", labels))
                super().__init__(labels)

            def encode(self, values):
                events.append(("encode", values))
                return super().encode(values)

        original = tuple(frames)
        expected = [literal(names, row) for row in original]
        got = validate((names, frames, Recording))
        self.assertIs(type(got), list)
        self.assertTrue(all(type(reply) is bytes for reply in got))
        one_run = [("open", names)] + [("encode", row) for row in original]
        self.assertEqual(events, one_run * 2)
        self.assertEqual(len(frames), len(original))
        self.assertTrue(all(a is b for a, b in zip(frames, original)))
        frames.clear()
        self.assertEqual(got[0], wire)
        self.assertEqual(got, expected)

    def test_mixed_values(self):
        for seed in (1, 2):
            rng = Random(seed)
            names = ["", "é", "e\u0301", "\0", "\n", "\\", "\U0001f60a"]
            names.extend(f"n{i}" for i in range(18))
            rng.shuffle(names)
            names = tuple(names)
            choices = (None, 0, -1, 10**18, -(10**18), "0", "", "null", "é", "\udc00",
                       "\ud800", "\U0001f60a", '"\\/\r\t\n', "".join(map(chr, range(32))))
            frames = [tuple(rng.choice(choices) for _ in names) for _ in range(40)]
            expected = [literal(names, row) for row in frames]
            self.assertEqual(validate((names, frames, FixtureWriter)), expected)

    def test_counts(self):
        for n, f in ((5, 200), (750, 40)):
            sample = small(n, f)
            result = validate(sample)
            self.assertEqual(len(result), f)
            self.assertEqual(result[0], literal(sample[0], sample[1][0]))
        for n, f in ((3, 200), (801, 40), (40, 39), (5, 201)):
            self.assertRaises(ValueError, validate, small(n, f))
        for n, f in ((4, 200), (800, 40), (9, 111), (219, 137)):
            self.assertRaisesRegex(ValueError, "scalar slots", validate, small(n, f))

    def test_code_point_and_integer_boundaries(self):
        names, frames, factory = small()
        text = "\U0001f600" * 2048
        names = (text,) + names[1:]
        frames[-1] = (text, -(10**18), 10**18) + frames[-1][3:]
        self.assertEqual(validate((names, frames, factory))[-1], literal(names, frames[-1]))
        self.assertRaises(ValueError, validate, ((text + "x",) + names[1:], frames, factory))
        for invalid in (text + "x", -(10**18) - 1, 10**18 + 1):
            frames[-1] = (invalid,) + frames[-1][1:]
            self.assertRaises(ValueError, validate, (names, frames, factory))

    def test_strict_byte_budget(self):
        limit = 4 * 1024**2
        for delta in (-1, 0, 1):
            names, frames, factory = near_limit(delta)
            size = 63 * len(literal(names, frames[0])) + len(literal(names, frames[-1]))
            self.assertEqual(size, limit + delta)
            if delta < 0:
                result = validate((names, frames, factory))
                self.assertEqual(sum(map(len, result)), size)
            else:
                self.assertRaisesRegex(ValueError, "4 MiB", validate, (names, frames, factory))

    def test_shapes(self):
        class Tuple(tuple):
            pass

        class List(list):
            pass

        sample = small()
        n, f, w = sample
        for bad in (list(sample), Tuple(sample), (list(n), f, w), (Tuple(n), f, w),
                    (n, tuple(f), w), (n, List(f), w), (n, f, None)):
            self.assertRaises(TypeError, validate, bad)
        for bad in (sample[:2], sample + (1,), ((n[-1],) + n[1:], f, w)):
            self.assertRaises(ValueError, validate, bad)
        for row in (list(f[0]), Tuple(f[0])):
            self.assertRaises(TypeError, validate, (n, f[:-1] + [row], w))
        for row in (f[0][:-1], f[0] + (None,)):
            self.assertRaises(ValueError, validate, (n, f[:-1] + [row], w))

    def test_exact_types_before_writer_construction(self):
        class Number(int):
            pass

        class Text(str):
            pass

        def unexpected(names):
            raise AssertionError("invalid sample reached the writer")

        names, frames, _ = small()
        for x in (None, 1, False, Text("name"), b"name"):
            self.assertRaises(TypeError, validate, ((x,) + names[1:], frames, unexpected))
        for x in (True, False, 0.0, float("nan"), Number(1), Text("x"), b"", bytearray(), [], {}, ()):
            frames[-1] = (x,) + frames[-1][1:]
            self.assertRaises(TypeError, validate, (names, frames, unexpected))


class FaultTests(unittest.TestCase):
    def test_wrong_representations(self):
        class Blob(bytes):
            pass

        class Broken(FixtureWriter):
            def encode(self, values):
                return damage(super().encode(values))

        names, frames, _ = unusual()
        for damage in (Blob, bytearray, memoryview, bytes.decode, lambda b: b[:-1],
                       lambda b: b[:-1] + b"\r\n", lambda b: b + b"\n",
                       lambda b: b.replace(b",", b", ", 1),
                       lambda b: b.replace(br"\u00e9", br"\u00E9"),
                       lambda b: b.replace(b",0]", b",false]")):
            self.assertRaisesRegex(AssertionError, "writer 1 frame 0", validate,
                                   (names, frames, Broken))

    def test_second_writer_last_frame(self):
        runs = 0

        class Late(FixtureWriter):
            def __init__(self, names):
                nonlocal runs
                runs += 1
                self.index = 0
                super().__init__(names)

            def encode(self, values):
                self.index += 1
                wire = super().encode(values)
                return wire[:-1] if runs == 2 and self.index == 40 else wire

        names, frames, _ = small()
        offset = len(literal(names, frames[-1])) - 1
        mismatch = f"writer 2 frame 39 differs at byte {offset}$"
        self.assertRaisesRegex(AssertionError, mismatch, validate, (names, frames, Late))

    def test_stale_and_reused_writers(self):
        class Stale(FixtureWriter):
            def encode(self, values):
                if not hasattr(self, "saved"):
                    self.saved = super().encode(values)
                return self.saved

        names, frames, _ = unusual()
        self.assertRaisesRegex(AssertionError, "frame 1", validate, (names, frames, Stale))
        singleton = FixtureWriter(names)
        sample = names, frames, lambda n: singleton
        self.assertRaisesRegex(AssertionError, "reused", validate, sample)

    def test_alias_mutation(self):
        def equivalent_replacement(frames):
            frames[-1] = tuple(list(frames[-1]))

        class Mutates(FixtureWriter):
            def encode(self, values):
                change(frames)
                return super().encode(values)

        for change in (list.pop, list.reverse, equivalent_replacement):
            names, frames, _ = small()
            self.assertRaisesRegex(AssertionError, "frame list", validate, (names, frames, Mutates))

        def destructive_factory(names):
            frames.clear()
            return FixtureWriter(names)

        names, frames, _ = small()
        self.assertRaisesRegex(AssertionError, "frame list", validate,
                               (names, frames, destructive_factory))

    def test_missing_or_failing_methods(self):
        def crash(names):
            raise RuntimeError

        names, frames, _ = small()
        with self.assertRaisesRegex(AssertionError, "construction") as problem:
            validate((names, frames, crash))
        self.assertIsInstance(problem.exception.__cause__, RuntimeError)
        with self.assertRaisesRegex(AssertionError, "frame 0") as problem:
            validate((names, frames, lambda n: object()))
        self.assertIsInstance(problem.exception.__cause__, AttributeError)


if __name__ == "__main__":
    unittest.main()
