"""Exact byte and code point edit windows. Set SPEEDUPS_BUILD_FASTDIFF=1 for native tests."""
from importlib import resources
from itertools import product
import os
from pathlib import Path
from random import Random
import sys
import sysconfig
from tempfile import TemporaryDirectory
from types import ModuleType
import unittest
from unittest.mock import patch

from speedups import fastdiff


SUPPORTED = (sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
             and sys.platform in ("darwin", "linux")
             and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"))
REQUESTED = os.environ.get("SPEEDUPS_BUILD_FASTDIFF") == "1"
NAME = "_fastdiff" + (sysconfig.get_config_var("EXT_SUFFIX") or "")


def unexpected(*args, **kwargs):
    raise AssertionError("unexpected compiler, import or user hook")


class Offset(int):
    __index__ = __int__ = __le__ = __lt__ = unexpected


class Text(str):
    __getitem__ = __len__ = __eq__ = unexpected


class Data(bytes):
    __getitem__ = __len__ = __eq__ = unexpected


def oracle(old, new, offsets):
    """Use scalar equality for exact bounds and a literal block auction for peel."""
    a, b, p, q = offsets or (0, len(old), 0, len(new))
    x, y = old[a:b], new[p:q]
    head = 0
    while head < min(len(x), len(y)) and x[head] == y[head]:
        head += 1
    tail = 0
    while tail < min(len(x), len(y)) - head and x[-1-tail] == y[-1-tail]:
        tail += 1
    precise = a + head, b - tail, p + head, q - tail
    size = 32
    while size <= min(len(x), len(y)):
        size *= 2
    while size > 32:
        size //= 2
        if size <= min(len(x), len(y)) and x[:size] == y[:size]:
            a, p = a + size, p + size
            x, y = x[size:], y[size:]
        if size <= min(len(x), len(y)) and x[-size:] == y[-size:]:
            b, q = b - size, q - size
            x, y = x[:-size], y[:-size]
    return precise, (a, b, p, q)


class WindowChecks:
    def check(self, old, new, *offsets):
        for name, expected in zip(("bounds", "peel"), oracle(old, new, offsets)):
            got = getattr(self.api, name)(old, new, *offsets)
            self.assertIs(type(got), tuple)
            self.assertTrue(all(type(i) is int for i in got))
            self.assertEqual(got, expected, (name, len(old), len(new), offsets))

    def test_all_short_windows_and_identity(self):
        def windows(s):
            return [(i, j) for i in range(len(s)+1) for j in range(i, len(s)+1)]

        for old, new in (("a\0aba", "ba\0ab"), (b"\x00abba", b"baa\xff")):
            self.check(old[:0], new[:0])
            for left, right in product(windows(old), windows(new)):
                self.check(old, new, *left, *right)
            for left, right in product(windows(old), repeat=2):
                self.check(old, old, *left, *right)
        for raw in ("ab"*2048, b"ab"*2048):
            self.check(raw, raw, 0, 4041, 2, 4096)
            self.check(raw, raw, 17, 3072, 17, 2048)

    def test_repeats_and_competing_cuts(self):
        for unit, mark in ((b"x", b"\0"), ("x", "\udfff")):
            old, new = unit*64, unit*32 + mark + unit*64
            self.assertEqual(self.api.bounds(old, new), (32, 32, 32, 65))
            self.assertEqual(self.api.peel(old, new), (0, 0, 0, 33))
            for n in (31, 32, 33, 63, 64, 65, 95, 96, 127, 128, 129, 255, 256, 257,
                      319, 320, 321, 1023, 1024, 1343, 1344, 4097, 66001):
                old = unit*n
                for i in (0, n//2, max(0, n-32), n):
                    new = old[:i] + mark + old[i:]
                    self.check(old, new)
                    self.check(new, old)
                self.check(old, old + unit*32)

    def test_unicode_widths_and_surrogates(self):
        chars = "\0\x7f\x80\xff\u0100\u0200\u07ff\u0800\ud7ff\ud800\udfff\ue000\uffff"
        chars += "\U00010000\U00020000\U0010ffff"
        for i, (x, y) in enumerate(product(chars, repeat=2)):
            a, b = "s"*(31+i%4), "\0"*(95+i%5)
            self.check(a+x+b, a+y+b)
            # Even when the windows are ASCII, their owners may have different widths.
            self.check(x+a+"X"+b, y+y+a+"Y"+b, 1, len(a+b)+2, 2, len(a+b)+3)
            self.check(x+a+b, a+b+y, 1, len(a+b)+1, 0, len(a+b))
        self.check("\ud83d\ude00"*64, "\U0001f600"*64)

    def test_seeded_overlapping_splices(self):
        rng = Random(9713)
        for _ in range(240):
            unit = rng.choice((b"ba", b"\0ABA", "xy", "\ud800_\U0001f600"))
            raw = unit*rng.randrange(10, 320)
            start, end = sorted(rng.choices(range(len(raw)+1), k=2))
            edited = raw[:start] + unit*rng.randrange(60) + raw[end:]
            self.check(raw, edited)
            self.check(raw, edited, start//2, end, 0, len(edited))

    def test_offsets_and_plain_types_only(self):
        for fn in (self.api.bounds, self.api.peel):
            for args in ((), ("a",), (b"a", "a"), (None, None), (1, 1), ([], []),
                         (Text("x"), Text("x")), (Data(b"x"), Data(b"x")),
                         (bytearray(b"a"),)*2, (memoryview(b"x"),)*2,
                         ("a", "a", 0), ("a", "a", 0, 1, 0), ("a", "a", 0, 1, 0, 1, 0)):
                with self.assertRaises(TypeError):
                    fn(*args)
            with self.assertRaises(TypeError):
                fn(old=b"a", new=b"a")
            for i in range(4):
                window = [0, 3, 1, 4]
                for error, values in ((TypeError, (None, True, False, 1.0, Offset(1))),
                                      (ValueError, (-1, 5, 10**100, -10**100))):
                    for value in values:
                        window[i] = value
                        with self.assertRaises(error):
                            fn(b"abc", b"abcd", *window)
            for window in ((2, 1, 0, 3), (0, 3, 2, 1), (0, 4, 0, 3)):
                with self.assertRaises(ValueError):
                    fn("abc", "abcd", *window)
            self.assertEqual(fn("", ""), (0, 0, 0, 0))


class PythonTests(WindowChecks, unittest.TestCase):
    api = fastdiff

    def test_source_and_platform(self):
        self.assertTrue(resources.files("speedups").joinpath("diff.c").is_file())
        with patch.object(sys, "platform", "unsupported"):
            for op in (fastdiff.build, fastdiff.load):
                with self.assertRaises(RuntimeError):
                    op("output")

    @unittest.skipUnless(SUPPORTED, "requires regular CPython on macOS or Linux")
    def test_explicit_path_only(self):
        with TemporaryDirectory() as tmp, patch("subprocess.run", side_effect=unexpected):
            root = Path(tmp)
            for name in ("_fastdiff.py", "_fastdiff.so", "_fastdiff.abi3.so", NAME+".bak"):
                with self.assertRaises(ValueError):
                    fastdiff.load(root/name)
            with self.assertRaises(FileNotFoundError):
                fastdiff.load(root/NAME)
            (root/NAME).mkdir()
            with self.assertRaises(ValueError):
                fastdiff.load(root/NAME)
            with self.assertRaises(ValueError):
                fastdiff.build(root)


@unittest.skipUnless(SUPPORTED and REQUESTED, "set SPEEDUPS_BUILD_FASTDIFF=1 on supported CPython")
class NativeTests(WindowChecks, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory(prefix="fast diff ")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve() / "build here"
        cls.binary = fastdiff.build(cls.root)
        cls.api = fastdiff.load(cls.binary)

    def test_loader(self):
        self.assertEqual(self.binary, self.root/NAME)
        self.assertEqual(list(self.root.iterdir()), [self.binary])
        before = self.binary.read_bytes()
        with self.assertRaises(ValueError):
            fastdiff.build(self.root)
        self.assertEqual(self.binary.read_bytes(), before)
        aliases = {s: ModuleType(s) for s in ("_fastdiff", "speedups._fastdiff")}
        paths = sys.path.copy()
        with (patch.dict(sys.modules, aliases), patch("subprocess.run", side_effect=unexpected),
              patch.object(resources, "files", side_effect=unexpected)):
            for _ in range(2):
                loaded = fastdiff.load(str(self.binary))
                self.assertEqual(loaded.bounds("oak", "oaky"), (3, 3, 3, 4))
            self.assertEqual(sys.path, paths)
            for name in aliases:
                self.assertIs(sys.modules[name], aliases[name])


if __name__ == "__main__":
    unittest.main()
