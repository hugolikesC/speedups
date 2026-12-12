"""Portable checks by default. Opt into local builds with SPEEDUPS_BUILD_FASTQUERIES=1."""
from hashlib import sha256
from importlib import resources
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from types import ModuleType
import unittest
from unittest.mock import patch
import weakref

from speedups.fastqueries import build, load


SUPPORTED = (sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
             and sys.platform in ("darwin", "linux")
             and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"))
REQUESTED = os.environ.get("SPEEDUPS_BUILD_FASTQUERIES") == "1"
NAME = "_fastqueries" + (sysconfig.get_config_var("EXT_SUFFIX") or "")


def price(q, read, ask):
    return read(q) if q < 3 else ask(ask(2))


class SourceTests(unittest.TestCase):
    def test_source_matches_benchmark(self):
        source = resources.files("speedups").joinpath("queries.c").read_bytes()
        self.assertEqual(sha256(source).hexdigest(),
                         "fc363302b822927a7163131c4ee8f2ea3a356c09f7658b19ff177e162e65f543")

    def test_unsupported_build(self):
        with patch.object(sys, "platform", "unsupported"):
            with self.assertRaises(RuntimeError):
                load("anything")
            with self.assertRaises(RuntimeError):
                build("anything")

    @unittest.skipUnless(SUPPORTED, "needs a supported CPython")
    def test_only_explicit_paths(self):
        with TemporaryDirectory() as folder, patch("subprocess.run", side_effect=AssertionError):
            path = Path(folder) / NAME
            for name in ("_fastqueries", "_fastqueries.so", "_fastqueries.py", "_fastqueries.abi3.so",
                         NAME.replace("_fastqueries", "_fastrows"), NAME + ".old"):
                with self.assertRaises(ValueError):
                    load(path.with_name(name))
            with self.assertRaises(FileNotFoundError):
                load(path)
            path.mkdir()
            with self.assertRaises(ValueError):
                load(path)


@unittest.skipUnless(REQUESTED and SUPPORTED, "set SPEEDUPS_BUILD_FASTQUERIES=1 on supported CPython")
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory(prefix="queries test ")
        cls.addClassCleanup(folder.cleanup)
        cls.directory = Path(folder.name).resolve() / "inner build"
        cls.binary = build(cls.directory)
        cls.make = staticmethod(load(cls.binary))

    def test_loader(self):
        self.assertEqual(self.binary, self.directory / NAME)
        self.assertEqual(list(self.directory.iterdir()), [self.binary])
        original = self.binary.read_bytes()
        with self.assertRaises(ValueError):
            build(self.directory)
        self.assertEqual(self.binary.read_bytes(), original)
        paths = sys.path.copy()
        aliases = {n: ModuleType(n) for n in ("_fastqueries", "speedups._fastqueries")}
        with (patch.dict(sys.modules, aliases), patch.object(resources, "files", side_effect=AssertionError),
              patch.object(subprocess, "run", side_effect=AssertionError)):
            for _ in range(2):
                self.assertEqual(load(str(self.binary))((2, 5, 0), 4, price).apply({}, (3,)), (2,))
            for name in aliases:
                self.assertIs(sys.modules[name], aliases[name])
            self.assertEqual(paths, sys.path)

    def test_checked_calls(self):
        engine = self.make(initial=(7, 7, 0), count=4, compute=price)
        original = engine.apply({}, (3, 1, 3))
        self.assertEqual(original, (7, 7, 7))
        self.assertEqual(engine.apply({2: 1}, (3,)), (7,))
        self.assertEqual(engine.apply({1: 8}, ()), ())
        with self.assertRaises(IndexError):
            engine.apply({1: 10}, (3, 4))
        with self.assertRaises(TypeError):
            engine.apply({1: True}, ())
        with self.assertRaises(ValueError):
            engine.apply({0: 10**18 + 1}, ())
        self.assertEqual(engine.apply({}, (3, 1)), (8, 8))
        self.assertIsNone(engine.clear())
        self.assertEqual(engine.apply({}, (3, 3)), (8, 8))
        self.assertEqual(original, (7, 7, 7))
        ref = weakref.ref(engine)
        del engine
        self.assertIsNone(ref())

    def test_folded_edits_and_failure(self):
        def total(q, read, ask):
            if q == 2:
                return ask(0) + ask(1)
            return 100 // read(q * 1024)

        engine = self.make((1,) * 1025, 3, total)
        self.assertEqual(engine.apply({}, (2,)), (200,))
        engine.apply({0: 2}, ())
        engine.apply({33: None}, ())
        self.assertEqual(engine.apply({1024: 4}, (2,)), (75,))
        with self.assertRaises(ZeroDivisionError):
            engine.apply({0: 5, 1024: 0}, (2,))
        self.assertEqual(engine.apply({1024: 2}, (2,)), (70,))

    def test_depth_includes_cached_child(self):
        engine = self.make((), 25, lambda q, read, ask: ask(q - 1) if q else 1)
        self.assertEqual(engine.apply({}, (23,)), (1,))
        with self.assertRaises(ValueError):
            engine.apply({}, (24,))
        self.assertEqual(engine.apply({}, (0, 23)), (1, 1))


if __name__ == "__main__":
    unittest.main()
