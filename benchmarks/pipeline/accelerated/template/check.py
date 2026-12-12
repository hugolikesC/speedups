"""Synthetic differential and state-transition tests for the scalar writer."""

from itertools import product
from pathlib import Path
import json
import random
import sys
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate


LIMIT = 10**18
WEIRD = ("", "%d", "%(key)s", "%%", "\t\n", '"\\', "\x00", "é", "🐟", "\ud800",
         "\udfff", "\ud800\udc00", "\U00010000", "a\x7fz", "\u2028")
VALUES = (None, 0, 1, -2, LIMIT, -LIMIT, *WEIRD)


def reference(names, row):
    pairs = sorted(zip(names, row, strict=True))
    return (json.dumps(pairs, ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


class Tuple(tuple):
    pass


class Int(int):
    pass


class Str(str):
    pass


class Poison:
    def __eq__(self, other):
        raise AssertionError("unvalidated value compared")

    def __hash__(self):
        raise AssertionError("unvalidated value hashed")


class Tests(unittest.TestCase):
    def stream(self, names, rows):
        writer = candidate.make(names)
        retained = []
        for i, row in enumerate(rows):
            method = writer.encode if i % 2 else writer.encode_trusted
            actual = method(row)
            self.assertIs(type(actual), bytes)
            self.assertEqual(actual, reference(names, row))
            if i % 9 == 0:
                retained.append((row, actual))
                self.assertEqual(writer.encode(row), actual)
                self.assertEqual(writer.encode_trusted(tuple(list(row))), actual)
            if i % 37 == 36:
                writer.clear()
                writer.clear()
                self.assertEqual(writer.encode(row), actual)
        writer.clear()
        for row, answer in retained:
            self.assertEqual(answer, reference(names, row))

    def test_input_validation(self):
        for names in ("a", ["a"], (1,), Tuple(("k",)), (Str("k"),), (Poison(),)):
            with self.assertRaises(TypeError):
                candidate.make(names)
        for names in (("a", "a"), ("", "x", ""), ("\udfff", "\udfff")):
            with self.assertRaises(ValueError):
                candidate.make(names)
        names = ("z", "a")
        writer = candidate.make(names)
        good = (1, "ok")
        reply = writer.encode_trusted(good)
        for method in (writer.encode, writer.encode_trusted):
            for row in (list(good), Tuple(good), None, "", Poison()):
                with self.assertRaises(TypeError):
                    method(row)
            for row in ((), (1,), good + (None,)):
                with self.assertRaises(ValueError):
                    method(row)
        for invalid in (True, False, 1.0, Int(1), Str("ok"), Poison(), {}, b"", [], ()):
            with self.assertRaises(TypeError):
                writer.encode((invalid, "ok"))
        for invalid in (-LIMIT - 1, LIMIT + 1, 10**300):
            with self.assertRaises(ValueError):
                writer.encode((1, invalid))
        self.assertIs(writer.encode(good), reply)
        self.assertEqual(reply, reference(names, good))
        self.assertEqual(writer.encode((0, "ok")), reference(names, (0, "ok")))

    def test_tiny(self):
        self.stream((), [()] * 50)
        self.stream(("",), [(x,) for x in VALUES])
        self.stream(("%s", "\x00", '"'), product((None, 0, -LIMIT, LIMIT, "", "%d"), repeat=3))

    def test_template_and_fallback(self):
        names = WEIRD[::-1]
        n = len(names)
        rows = [tuple(i + step for i in range(n)) for step in (2, 3, 4)]
        rows.extend([(LIMIT,) * n, (-LIMIT,) * n])
        # Force a non-integer or non-string through each sorted position.
        for j in range(n):
            for fill, change in ((8, "123"), (9, None), ("x", 2), ("y", None)):
                rows.append(tuple(change if i == j else fill for i in range(n)))
        rows.extend([tuple(WEIRD), tuple(reversed(WEIRD)), tuple(range(n))])
        self.stream(names, rows)
        writer = candidate.make(names)
        for row in rows[:3]:
            writer.encode(row)
        self.assertIsInstance(writer._template, bytes)
        self.assertFalse(writer._fragments)
        writer.clear()
        self.assertEqual(writer.encode(rows[3]), reference(names, rows[3]))

    def test_boundaries_and_transitions(self):
        rng = random.Random(64781)
        for n in (2, 7, 31, 32, 33, 47, 48, 49, 96, 126, 127, 128, 129,
                  143, 144, 145, 191, 192, 193, 257, 576, 1031):
            names = [f"{i:04d}" + WEIRD[i % len(WEIRD)] for i in range(n)]
            rng.shuffle(names)
            self.stream(tuple(names), self.trace(n, rng))
            self.stream(tuple(sorted(names)), self.trace(n, rng))

    @staticmethod
    def trace(n, rng):
        values = list(range(n))
        yield tuple(values)
        for cycle in range(3):
            for edits in (1, 1, 1, n // 5, 1, 2, n, 1, 1, 1, n // 2, n, 1):
                for i in rng.sample(range(n), edits):
                    values[i] = rng.choice(VALUES)
                yield tuple(values)
            for shift in (0, -100, 100):
                values = [shift + i for i in range(n)]
                yield tuple(values)
            values = [WEIRD[(i + cycle) % len(WEIRD)] for i in range(n)]
            yield tuple(values)
            values = [None] * n
            yield tuple(values)

    def test_nonlocal_pages_and_clear(self):
        names = tuple(f"{i:03d}" for i in reversed(range(320)))
        writer = candidate.make(names)
        row = [None] * len(names)
        writer.encode(tuple(row))
        for i in (0, 32, 31, 63, 64, 47, 48, 319):
            row[i] = "%\x00" * (201 + i)
            self.assertEqual(writer.encode(tuple(row)), reference(names, row))
        self.assertIsNotNone(writer._pages)
        for i in range(0, 320, 48):
            row[i] = -41
        self.assertEqual(writer.encode(tuple(row)), reference(names, row))
        self.assertTrue(writer._scattered)
        for i in (33, 67, 209, 18):
            row[i] = 1
            self.assertEqual(writer.encode(tuple(row)), reference(names, row))
        writer.clear()
        self.assertIsNone(writer._answer)
        self.assertIsNone(writer._previous)
        self.assertIsNone(writer._pages)
        self.assertFalse(any(writer._parts[1::2]))

    def test_recovery(self):
        names = tuple(map(str, range(256)))
        writer = candidate.make(names)
        old = tuple(range(256))
        answer = writer.encode(old)
        row = list(old)
        row[0], row[1] = "a", "b"
        with patch.object(candidate, "_quote", side_effect=['"a"', KeyboardInterrupt()]):
            with self.assertRaises(KeyboardInterrupt):
                writer.encode(tuple(row))
        self.assertEqual(writer.encode(old), reference(names, old))
        self.assertEqual(answer, reference(names, old))
        self.assertEqual(writer.encode(tuple(row)), reference(names, row))


if __name__ == "__main__":
    unittest.main()
