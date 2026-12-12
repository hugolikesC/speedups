"""Public BytePair checks. Native coverage requires an explicit --library."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib.resources import files
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from speedups import bytepair
from speedups.bytepair import BytePair


class BytePairTests(unittest.TestCase):
    libraries = (None,)

    def counters(self, first, second):
        for library in self.libraries:
            pair = BytePair(first, second, library)
            self.assertEqual((pair.first, pair.second), (first, second))
            if library is None:
                self.assertEqual(pair.backend, "builtin")
            else:
                self.assertIn(pair.backend, ("neon", "portable"))
            yield pair

    def test_read_only_settings_and_slots(self):
        for pair in self.counters(0, 255):
            self.assertFalse(hasattr(pair, "__dict__"))
            for name in ("first", "second", "backend", "extra"):
                with self.assertRaises(AttributeError):
                    setattr(pair, name, 5)

    def test_targets_and_lengths(self):
        class Integer(int):
            pass

        class Misleading(bytearray):
            def __len__(self):
                return 1000000

        class Bytes(bytes):
            pass

        for value in (True, False, 0.0, Integer(2), b"a", None):
            with self.assertRaises(TypeError):
                BytePair(value, 0)
            with self.assertRaises(TypeError):
                BytePair(0, value)
        for value in (-1, 256, 2**90):
            with self.assertRaises(ValueError):
                BytePair(value, 0)
            with self.assertRaises(ValueError):
                BytePair(0, value)
        for pair in self.counters(1, 2):
            for data in ("abcd", [1, 2], memoryview(b"ab"), Misleading(b"x"), Bytes(b"a")):
                with self.assertRaises(TypeError):
                    pair.count(data, 70000)
            for n in (True, Integer(1), 0.0):
                with self.assertRaises(TypeError):
                    pair.count(b"ab", n)
                with self.assertRaises(TypeError):
                    pair.count_file("unused", n)
            for n in (-1, 3, 2**90):
                with self.assertRaises(ValueError):
                    pair.count(bytearray(b"ab"), n)
            for n in (0, -1):
                with self.assertRaises(ValueError):
                    pair.count_file("unused", n)

    def test_prefixes_and_reduction_boundaries(self):
        rng = Random(7192)
        sizes = [0, 1, 2, 63, 64, 65, 2047, 2048, 2049, 16319, 16320, 16321, 32641, 65539]
        cases = [(0, 255), (255, 0), (10, 10), (255, 255), (128, 205), (44, 34)]
        pairs = [p for a, b in cases for p in self.counters(a, b)]
        for n in sizes:
            for data in (rng.randbytes(n), b"\xff" * n, b"\n" * n, b"\0" * n):
                expected = Counter(data)
                tail = bytearray(data + b"\x00\xff,\x22\n")
                for p in pairs:
                    target = expected[p.first], expected[p.second]
                    self.assertEqual(p.count(data), target)
                    self.assertEqual(p.count(data, None), target)
                    self.assertEqual(p.count(tail, n), target)
                self.assertEqual(tail, data + b"\x00\xff,\x22\n")
                tail.clear()  # A lingering buffer export would prevent this.

    @unittest.skipUnless(sys.implementation.name == "cpython" and sys.getprofile() is None,
                         "requires CPython call profiling")
    def test_builtin_scans_equal_targets_once(self):
        for counter in self.counters(233, 233):
            for data in (b"\xe9" * 4096, bytearray(b"\xe9" * 4096)):
                for length in (2047, None) if counter.backend == "builtin" else (2047,):
                    hits = []

                    def trace(frame, event, arg):
                        if (event == "c_call" and getattr(arg, "__self__", None) is data
                                and getattr(arg, "__name__", None) == "count"):
                            hits.append(1)

                    try:
                        sys.setprofile(trace)
                        result = counter.count(data, length)
                    finally:
                        sys.setprofile(None)
                    self.assertEqual(result, (length or 4096,) * 2)
                    self.assertEqual(hits, [1])

    def test_files_archives_and_last_block(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "samples.bin"
            archive = Path(tmp) / "records.zip"
            data = b"a\r\nb,\n\0" * 1783 + b","
            with ZipFile(archive, "w") as output:
                output.writestr("samples.bin", data)
            raw = archive.read_bytes()
            for p in self.counters(44, 10):
                with self.assertRaises(FileNotFoundError):
                    p.count_file(path)
                path.write_bytes(b"")
                self.assertEqual(p.count_file(path), (0, 0))
                path.write_bytes(data)
                for block in (5, 2047, 2048, 4096, 32768):
                    self.assertEqual(p.count_file(path, block), (1784, 3566))
                self.assertEqual(p.count_file(str(archive)), (raw.count(44), raw.count(10)))
                path.unlink()

    def test_independent_callers(self):
        for pair in self.counters(99, 120):
            def task(i):
                data = bytearray(b"c" * (65536 + i) + b"x" * (37 - i))
                return pair.count(data)

            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(task, range(32)))
            self.assertEqual(results, [(65536 + i, 37 - i) for i in range(32)])

    def test_explicit_loading_errors_propagate(self):
        failure = OSError("library unavailable")
        with patch.object(bytepair, "_bind", side_effect=failure) as bind:
            with self.assertRaises(ValueError):
                BytePair(0, 256, library="unavailable")
            bind.assert_not_called()
            with self.assertRaises(OSError) as caught:
                BytePair(0, 255, library="unavailable")
            self.assertIs(caught.exception, failure)
            bind.assert_called_once_with("unavailable")

    def test_optional_library_and_buffer_release_on_failure(self):
        # Stand in for the native binding without loading a library.
        data = bytearray(b"x" * 4096)
        calls = []

        def fail(ptr, n, a, b, result):
            calls.append((n, a, b))
            with self.assertRaises(BufferError):
                data.append(1)
            raise RuntimeError("simulated native failure")

        class Stub:
            scan_pair = staticmethod(fail)

        binding = Stub(), list, bytes, lambda view: view, lambda view: 0
        with patch.object(bytepair, "_bind", return_value=("portable", binding)) as bind:
            self.assertEqual(BytePair(120, 10).count(data), (4096, 0))
            bind.assert_not_called()
            counter = BytePair(120, 10, "explicit-library")
            bind.assert_called_once_with("explicit-library")
        self.assertEqual(counter.count(data, 2047), (2047, 0))
        self.assertEqual(calls, [])
        try:
            counter.count(data, 2048)
        except RuntimeError as exc:
            self.assertEqual(str(exc), "simulated native failure")
            data.append(0)  # Resizable even with the traceback still alive.
        else:
            self.fail("native exception did not propagate")
        self.assertEqual(calls, [(2048, 120, 10)])

        def shrink_before_export(buf):
            buf.clear()
            return memoryview(buf)

        with patch.object(bytepair, "memoryview", shrink_before_export, create=True):
            with self.assertRaises(ValueError):
                counter.count(data, 2048)
        self.assertEqual(calls, [(2048, 120, 10)])
        data.append(1)

    def test_packaged_source_and_zip_import_without_ctypes(self):
        package = files("speedups")
        source = package.joinpath("pair.c").read_bytes()
        self.assertIn(b"void scan_pair(", source)
        archive_source = (Path(__file__).resolve().parents[1] /
                          "labs/history/live/next/scan/pair/pair.c")
        if archive_source.is_file():
            self.assertEqual(source, archive_source.read_bytes())
        # Exercise the documented resource lookup with no extracted files.
        with TemporaryDirectory() as tmp:
            archive = Path(tmp) / "example.zip"
            with ZipFile(archive, "w") as output:
                output.writestr("speedups/__init__.py", "")
                output.writestr("speedups/bytepair.py", package.joinpath("bytepair.py").read_bytes())
                output.writestr("speedups/pair.c", source)
            code = """
import hashlib
from importlib.resources import files
import sys
sys.modules["ctypes"] = None
sys.path.insert(0, sys.argv[1])
from speedups.bytepair import BytePair
if BytePair(99, 120).count(b"ccx" * 2048) != (4096, 2048):
    raise RuntimeError("wrong built-in counts")
data = files("speedups").joinpath("pair.c").read_bytes()
if hashlib.sha256(data).hexdigest() != sys.argv[2]:
    raise RuntimeError("wrong packaged source")
"""
            subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code, archive,
                            sha256(source).hexdigest()], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--library", type=Path)
    config, rest = parser.parse_known_args()
    if config.library is not None:
        BytePairTests.libraries = (None, config.library)
    unittest.main(argv=[sys.argv[0], *rest])
