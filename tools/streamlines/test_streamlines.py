"""Synthetic temporary files and simulated ticks only."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import count, product
import json
import os
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import Times, Version, analyze, app, directory_files
from .__main__ import main


def model(raw, top, width):
    sizes = [len(line) for line in raw.split(b"\n")]
    winners = sorted(enumerate(sizes, 1), key=lambda p: (-p[1], p[0]))[:top]
    return Version(len(raw), len(sizes), sum(n != 0 for n in sizes),
                   sum(n > width for n in sizes), tuple(winners))


class StreamTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # Some systems advertise their temporary location through a symlink.
        self.root = Path(tmp.name).resolve(strict=True)
        protected = patch.object(app, "perf_counter_ns", side_effect=AssertionError("real clock"))
        protected.start()
        self.addCleanup(protected.stop)

    def file(self, name, data):
        path = self.root / name
        path.write_bytes(data)
        return path

    def cli(self, *args):
        with redirect_stdout(StringIO()) as out:
            main(list(map(str, args)))
        return out.getvalue()

    def test_lf_and_byte_width(self):
        texts = (b"", b"\n", b"a\r\n\t\n", "é\nx\nxy".encode(), b"\xff\x00\n x")
        files = [self.file(str(i), raw) for i, raw in enumerate(texts)]
        report = analyze(files, top=20, width=1)
        self.assertEqual(report.versions, tuple(model(x, 20, 1) for x in texts))
        self.assertEqual(report.versions[0].widest, ((1, 0),))
        self.assertEqual(report.versions[3].widest, ((1, 2), (3, 2), (2, 1)))
        self.assertEqual(report.timings_ns, ())
        self.assertEqual([p.read_bytes() for p in files], list(texts))

    def test_directory_order_pattern_and_explicit_order(self):
        p2 = self.file("02.bin", b"ab")
        p1 = self.file("01.bin", b"a")
        self.file("03.txt", b"not matched")
        (self.root / "04.bin").mkdir()
        self.assertEqual(directory_files(self.root, "*.bin"), (p1, p2))
        report = analyze([p2, p1, p2])
        self.assertEqual([x.byte_count for x in report.versions], [2, 1, 2])
        data = json.loads(self.cli("--directory", self.root, "--pattern", "*.bin", "--json"))
        self.assertEqual([x["byte_count"] for x in data["versions"]], [1, 2])
        self.assertNotIn(str(self.root), json.dumps(data))
        self.assertIn("Widest", self.cli(p1, p2))

    def test_growth_and_truncation(self):
        counts = (1, 2, 4, 3, 4, 7, 2, 8, 2, 9, 17, 1, 18, 32, 2, 31, 33, 5, 7)
        rng = Random(374)
        source = [b"\n".join(b"x" * rng.randrange(10) for _ in range(n)) for n in counts]
        files = tuple(self.file(str(i), raw) for i, raw in enumerate(source))
        for k in (1, 3, 8, 64):
            report = analyze(files, top=k, width=4)
            self.assertEqual(report.versions, tuple(model(x, k, 4) for x in source))
            self.assertEqual(report.rank_builds, 7)
            self.assertGreater(report.rank_edits, 0)

    def test_related_documents_all_strategies(self):
        start = b"A\n12345\n" * 1500
        middle = start[:4001] + b"\nz" + start[4001:]
        versions = (start, start + b"!", middle, middle, b"x" + middle[1:],
                    middle[:3456] + middle[3495:], b"", start)
        paths = [self.file(str(i), x) for i, x in enumerate(versions)]
        ticks = count(90, 123)
        with patch.object(app, "perf_counter_ns", ticks.__next__):
            report = analyze(paths, top=7, width=4, repeat=6)
        self.assertEqual(next(ticks), 90 + 6*6*123)
        self.assertEqual(report.timings_ns, (Times(123, 123, 123),) * 6)
        self.assertEqual(report.versions, tuple(model(x, 7, 4) for x in versions))
        self.assertGreater(report.merges, 0)
        self.assertLess(report.scan_bytes, sum(map(len, versions)))
        with patch.object(app, "perf_counter_ns", count(1, 20).__next__):
            self.assertIn("Whole-stream", self.cli("--repeat", 1, paths[0]))
            doc = json.loads(self.cli("--repeat", 1, "--json", paths[1]))
            self.assertEqual(doc["timings_ns"], [{"sort": 20, "heap": 20, "package": 20}])

    def test_split_law(self):
        samples = (b"", b"\n", b"x", b"\nx", b"a\n\nb\n", b"\0\xff", b"xxx")
        for width in (0, 2, 3):
            for x, y, z in product(samples, repeat=3):
                a, b, c = (app._scan(width, None, w) for w in (x, y, z))
                left = app._merge(width, None, app._merge(width, None, a, b), c)
                right = app._merge(width, None, a, app._merge(width, None, b, c))
                self.assertEqual(left, right)
                self.assertEqual(left, app._scan(width, None, x + y + z))

    def test_detect_changes_and_wrong_replies(self):
        file = self.file("v1", b"same")
        with patch.object(app, "read_version", side_effect=[b"same", b"size"]), \
                patch.object(app, "perf_counter_ns", count().__next__):
            with self.assertRaisesRegex(RuntimeError, "changed between"):
                analyze([file], repeat=1)
        with patch.object(app._Reader, "apply", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "disagrees"):
                analyze([file])
        with patch.object(app, "perf_counter_ns", return_value=1):
            with self.assertRaisesRegex(RuntimeError, "resolution"):
                analyze([file], repeat=1)
        a, bc = self.file("a", b"a"), self.file("bc", b"bc")
        ab, c = self.file("ab", b"ab"), self.file("c", b"c")
        self.assertNotEqual(analyze([a, bc]).input_sha256, analyze([ab, c]).input_sha256)

    def test_bad_paths_and_options(self):
        with self.assertRaises(ValueError):
            directory_files(self.root)
        valid = self.file("one", b"ok")
        for bad in ("", "../*"):
            with self.assertRaises(ValueError):
                directory_files(self.root, bad)
        with self.assertRaises(ValueError):
            directory_files("")
        with self.assertRaises(FileNotFoundError):
            analyze([valid, self.root / "missing"])
        for bad in ([], [self.root]):
            with self.assertRaises(ValueError):
                analyze(bad)
        with self.assertRaises(TypeError):
            analyze(str(valid))
        for args in (dict(top=True), dict(width=1.5), dict(repeat=False)):
            with self.assertRaises(TypeError):
                analyze([valid], **args)
        for args in (dict(top=0), dict(width=-1), dict(repeat=-1)):
            with self.assertRaises(ValueError):
                analyze([valid], **args)
        for args in ((), ("--directory", self.root, valid), ("--pattern", "*", valid),
                     ("--width", "-1", valid), (self.root / "missing",)):
            with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                self.cli(*args)

    def test_symbolic_links_and_special_files(self):
        sub = self.root / "versions"
        sub.mkdir()
        real = self.file("versions/01", b"real")
        alias = self.root / "alias"
        alias.symlink_to(real)
        via = self.root / "via"
        via.symlink_to(sub, target_is_directory=True)
        with self.assertRaises(ValueError):
            directory_files(self.root)
        with self.assertRaises(OSError):
            directory_files(via)
        with self.assertRaises(ValueError):
            analyze([alias])
        with self.assertRaises(OSError):
            analyze([via / "01"])
        fifo = self.root / "pipe"
        os.mkfifo(fifo)
        with self.assertRaises(ValueError):
            analyze([fifo])
        self.assertEqual(real.read_bytes(), b"real")


if __name__ == "__main__":
    unittest.main()
