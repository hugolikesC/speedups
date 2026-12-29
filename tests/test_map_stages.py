"""Value, callback order, isolation and work checks for the portable staged map."""
from pathlib import Path
from random import Random
import subprocess
import sys
import unittest

from speedups.first import map_stages


def forbidden(*args):
    raise AssertionError("unexpected operation")


class HostileType(type):
    __eq__ = __hash__ = forbidden


class Opaque(metaclass=HostileType):
    __eq__ = __lt__ = __hash__ = __bool__ = forbidden


class Number(int):
    __eq__ = __hash__ = forbidden


class Text(str):
    __eq__ = __hash__ = forbidden


class Binary(bytes):
    __eq__ = __hash__ = forbidden


class StagedMapTests(unittest.TestCase):
    def test_arguments(self):
        class Row(tuple):
            __len__ = __iter__ = __getitem__ = forbidden

        for args in ((0, str, ()), (str, None, ()), (int, str, []), (int, str, Row((1,)))):
            with self.assertRaises(TypeError):
                map_stages(*args)
        self.assertEqual(map_stages(forbidden, forbidden, ()), ())
        self.assertEqual(map_stages(prepare=abs, finish=str, items=(-3,)), ("3",))

    def test_interleaving_and_new_tables_each_call(self):
        calls = []

        def prepare(x):
            calls.append(("prepare", x))
            return x % 2

        def finish(x):
            calls.append(("finish", x))
            return None if x else False

        expected = [("prepare", 1), ("finish", 1), ("prepare", 3), ("prepare", 2),
                    ("finish", 0), ("prepare", 4)]
        for count in (1, 2):
            result = map_stages(prepare, finish, (1, 3, 2, 3, 4, 1) * 3000)
            self.assertIs(type(result), tuple)
            self.assertEqual(result, (None, None, False, None, False, None) * 3000)
            self.assertEqual(calls, expected * count)

    def test_distinct_inputs_and_late_repetition(self):
        items = tuple(range(8192))
        prepared, finished = [], []

        def prepare(x):
            prepared.append(x)
            return x // 64

        def finish(x):
            finished.append(x)
            return str(x)

        self.assertEqual(map_stages(prepare, finish, items), tuple(str(x//64) for x in items))
        self.assertEqual(prepared, list(items))
        self.assertEqual(finished, list(range(128)))
        for keys in (items[:2048] + (-2,) * 2048, (-2,) * 2048 + items[:2048]):
            finished.clear()
            self.assertEqual(map_stages(int, finish, keys), tuple(map(str, keys)))
            self.assertEqual(finished, list(dict.fromkeys(keys)))

    def test_repeating_cycle_with_distinct_ends(self):
        items = tuple(range(128)) * 64
        prepared, finished = [], []

        def prepare(x):
            prepared.append(x)
            return x // 16

        self.assertEqual(map_stages(prepare, finished.append, items), (None,) * len(items))
        self.assertEqual(prepared, list(range(128)))
        self.assertEqual(finished, list(range(8)))

    def test_opaque_keys_and_answers(self):
        values = (True, False, -0.0, 0.0, Number(1), Text("x"), Binary(b"x"), Opaque())
        token = Opaque()
        for items in (values * 40, (1,) * 80 + values + (1,) * 80):
            seen = []

            def finish(x):
                seen.append(id(x))
                return token

            result = map_stages(lambda x: x, finish, items)
            self.assertEqual(len(result), len(items))
            self.assertTrue(all(x is token for x in result))
            self.assertEqual(seen, ([id(items[0])] if type(items[0]) is int else []) +
                             [id(x) for x in items if type(x) is not int])
        seen = []
        self.assertEqual(map_stages(lambda x: 3, seen.append, values * 8), (None,) * 64)
        self.assertEqual(seen, [3])

    def test_distinct_types_and_hash_collisions(self):
        p = sys.hash_info.modulus
        keys = (1, "x", b"x", 0, b"", "", -1, -2, p, -p, 1 << 500, p * 2)
        values = (None, False, (), 0, Opaque(), NotImplemented, Ellipsis)
        calls = []

        # Build the oracle without cross-type comparisons under -bb.
        lookup = {(type(x), x): values[i % len(values)] for i, x in enumerate(keys)}

        def convert(x):
            calls.append(x)
            return lookup[type(x), x]

        items = tuple(range(len(keys) * 300))
        result = map_stages(lambda i: keys[i % len(keys)], convert, items)
        self.assertEqual(len(result), len(items))
        self.assertEqual(calls, list(keys))
        self.assertTrue(all(x is values[i % len(keys) % len(values)] for i, x in enumerate(result)))

    def test_rollover(self):
        items = (0, 0) + tuple(range(1, 4096)) + (0, 4096, 0)
        raw, final = [], []

        def prepare(x):
            raw.append(x)
            return x

        self.assertEqual(map_stages(prepare, final.append, items), (None,) * len(items))
        self.assertEqual(raw, list(range(4097)) + [0])
        self.assertEqual(final, raw)

    def test_errors_and_recovery(self):
        class Halt(StopIteration):
            pass

        for error in (KeyError, ValueError, KeyboardInterrupt, StopIteration, Halt):
            for phase in (0, 1):
                for items in ((-1,), tuple(range(4100)) + (-1, -2)):
                    calls = []

                    def callback(x):
                        calls.append(x)
                        if x == -1:
                            raise error("failure")
                        return x

                    functions = (callback, int) if phase == 0 else (int, callback)
                    stop = issubclass(error, StopIteration)
                    with self.assertRaises(RuntimeError if stop else error) as raised:
                        map_stages(*functions, items)
                    if stop:
                        self.assertIsInstance(raised.exception.__cause__, error)
                    self.assertEqual(calls, list(items[:items.index(-1)+1]))
                    self.assertEqual(map_stages(int, int, items), items)

    def test_boundaries_and_reentry(self):
        rng = Random(281151)
        for n in (1, 2, 31, 32, 63, 64, 65, 255, 4095, 4096, 4097, 8193):
            for width in (1, 15, n):
                keys = tuple(rng.randrange(width) for _ in range(n))
                for row in (keys, tuple(map(str, keys)), tuple(str(x).encode() for x in keys)):
                    expected = tuple(map(repr, map(int, row)))
                    self.assertEqual(map_stages(int, repr, row), expected)

        def nested(value):
            return map_stages(abs, str, (value, -value))

        self.assertEqual(map_stages(abs, nested, (2, -2, -1)), (("2", "2"), ("2", "2"), ("1", "1")))

    def test_light_import(self):
        import speedups
        folder = str(Path(speedups.__file__).parent.parent)
        subprocess.run([sys.executable, "-I", "-B", "-S", "-c", """
import sys
sys.path.insert(0, sys.argv[1])
before = set(sys.modules)
from speedups.first import map_stages
assert map_stages(abs, str, (2, -2, -2)) == ("2",) * 3
added = set(sys.modules) - before
assert not (added & {"pathlib", "typing", "speedups._native_build", "speedups._fused"})
""", folder], check=True)


if __name__ == "__main__":
    unittest.main()
