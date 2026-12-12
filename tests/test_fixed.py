"""Exercise exact JSON emission for fixed labels with and without validation."""
from itertools import product
import json
from random import Random
import unittest

from speedups import FixedRows


def reference(keys, vals):
    pairs = sorted(zip(keys, vals))
    return (json.dumps(pairs, ensure_ascii=True, separators=(",", ":")) + "\n").encode("ascii")


class TestFixedRows(unittest.TestCase):
    def test_any_label_order_and_reuse(self):
        emit = FixedRows(("z", "a")).encode
        first = emit((91, "ok"))
        self.assertEqual(first, b'[["a","ok"],["z",91]]\n')
        self.assertEqual(emit((91, "hold")), b'[["a","hold"],["z",91]]\n')
        self.assertEqual(first, b'[["a","ok"],["z",91]]\n')
        self.assertEqual(FixedRows(()).encode(()), b"[]\n")

    def test_types_and_failure_recovery(self):
        class Text(str):
            pass

        class Items(tuple):
            pass

        for names in ([], "x", Items(("x",)), (1,), (Text("x"),)):
            with self.assertRaises(TypeError):
                FixedRows(names)
        with self.assertRaises(ValueError):
            FixedRows(("dup", "dup"))
        obj = FixedRows(("field",))
        wanted = obj.encode((1,))
        for wrong in (True, False, 1.0, Text("x"), b"a", [1], {}, object()):
            with self.assertRaises(TypeError):
                obj.encode((wrong,))
            self.assertEqual(obj.encode((1,)), wanted)
        for n in (-10**18-1, 10**18+1):
            with self.assertRaises(ValueError):
                obj.encode((n,))
        for write in (obj.encode, obj.encode_trusted):
            for wrong in ([], None, Items((1,))):
                with self.assertRaises(TypeError):
                    write(wrong)
            for wrong in ((), (1, 2)):
                with self.assertRaises(ValueError):
                    write(wrong)
            self.assertEqual(write((1,)), wanted)

    def test_control_characters_and_equal_escapes(self):
        keys = ("", '"', "\ud800\udc00", "\U00010000", "\r\n", "ß", "\ud800")
        obj = FixedRows(keys)
        pool = (1, -10**18, 10**18, "\\", "\n", "\x00", None, '"', "", "🙂", "\udfff")
        for a, b in product(pool, repeat=2):
            row = (a, b, b, a, a, None, b)
            self.assertEqual(obj.encode(row), reference(keys, row))
            self.assertEqual(obj.encode_trusted(row), reference(keys, row))

    def test_sustained_edits(self):
        rng = Random(671264)
        for width in (1, 8, 33, 256):
            names = tuple(map(str, rng.sample(range(1000), width)))
            values = [None] * width
            obj = FixedRows(names)
            saved = []
            for i in range(128):
                if i % 17 == 0:
                    obj.clear()
                for j in rng.sample(range(width), [0, 1, width // 4, width][i % 4]):
                    values[j] = rng.choice((None, -1, 0, 7, "test", "ok", "🙂"))
                write = obj.encode if i % 3 else obj.encode_trusted
                saved.append((write(tuple(values)), reference(names, values)))
            obj.clear()
            self.assertTrue(all(a == b and type(a) is bytes for a, b in saved))
            self.assertIsNone(obj._previous)
            self.assertIsNone(obj._answer)
            self.assertTrue(all(v == "" for v in obj._parts[1::2]))
