"""Exercise the CSV example using only generated files in temporary folders."""

import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from csv_example import summarize
from replay import ReplayMiss


class CsvExampleTests(unittest.TestCase):
    def test_restarts_and_same_metadata_edits(self):
        with TemporaryDirectory() as tmp:
            a, b, db = [Path(tmp) / name for name in ("a.csv", "b.csv", "cache file.db")]
            source = b'group,value\nred,100000000000000000003\n"blue,west",+5\ngray,0\n'
            a.write_bytes(source)
            b.write_bytes(b'group,value\nred,-100000000000000000000\n"blue,west",-9\n')
            before = a.stat()
            script = Path(__file__).with_name("csv_example.py")

            def check(red, executed, *flags):
                proc = subprocess.run([sys.executable, "-B", script, *flags, a, b],
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(json.loads(proc.stdout), {"red": red, "blue,west": -4, "gray": 0})
                self.assertEqual(proc.stderr.strip(), f"executed={executed} hits={3-executed}")

            def replace(raw):
                a.write_bytes(raw)
                os.utime(a, ns=(before.st_atime_ns, before.st_mtime_ns))
                now = a.stat()
                self.assertEqual((now.st_size, now.st_mtime_ns),
                                 (before.st_size, before.st_mtime_ns))

            cache = ("--cache", db)
            check(3, 3)
            self.assertFalse(db.exists())
            check(3, 3, *cache)
            check(3, 0, *cache, "--replay")
            changed = source.replace(b"003", b"007")
            replace(changed)
            with self.assertRaises(ReplayMiss):
                summarize([a, b], db, replay_only=True)
            check(7, 2, *cache)
            replace(changed.replace(b"+5", b"05"))
            check(7, 1, *cache)
            check(7, 0, *cache, "--replay")
            replace(source)
            check(3, 0, *cache, "--replay")

    def test_duplicate_paths_and_bad_rows(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.csv"
            path.write_bytes(b"\xef\xbb\xbfgroup,value\r\nx,-9\r\n")
            self.assertEqual(summarize(path).outputs["totals"], {"x": -9})
            with self.assertRaises(ValueError):
                summarize([])
            with self.assertRaises(ValueError):
                summarize([path], replay_only=True)
            result = summarize([path, path], Path(tmp) / "cache.db")
            self.assertEqual(result.outputs["totals"], {"x": -18})
            self.assertEqual(result.hits, ("part-1",))
            with self.assertRaises(ValueError):
                summarize([path], path)
            for row in (b"x,1.5", b"x,1_2", b",1", b"x,2,3", b"x,", b"x,-",
                        b"x,++1", b"x,+-1", b"x, 1", "x,١".encode()):
                path.write_bytes(b"group,value\n" + row)
                with self.assertRaises(ValueError):
                    summarize([path])

    def test_input_cannot_double_as_cache_or_journal(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cache"
            for suffix in ("", "-journal", "-wal", "-shm"):
                with self.subTest(suffix=suffix):
                    csv_path = Path(str(path) + suffix)
                    raw = b"group,value\nx,11\n"
                    csv_path.write_bytes(raw)
                    with self.assertRaisesRegex(ValueError, "must be separate"):
                        summarize([csv_path], path)
                    self.assertEqual(csv_path.read_bytes(), raw)
                    csv_path.unlink()

    def test_field_limits_change_cache_identity(self):
        with TemporaryDirectory() as folder:
            db = Path(folder) / "cache.sqlite"
            source = Path(folder) / "input.csv"
            source.write_bytes(b"group,value\nlong-field,2\n")
            summarize(source, db)
            original = csv.field_size_limit(8)
            try:
                with self.assertRaises(ReplayMiss):
                    summarize(source, db, replay_only=True)
                with self.assertRaises(csv.Error):
                    summarize(source, db)
            finally:
                csv.field_size_limit(original)
            self.assertEqual(summarize(source, db, replay_only=True).executed, ())

    @unittest.skipUnless(hasattr(sys, "set_int_max_str_digits"), "runtime has no digit cap")
    def test_integer_limits_change_cache_identity(self):
        with TemporaryDirectory() as folder:
            db = Path(folder) / "cache.sqlite"
            source = Path(folder) / "input.csv"
            digits = b"1" * 700
            source.write_bytes(b"group,value\nx," + digits + b"\nx,-" + digits + b"\n")
            original = sys.get_int_max_str_digits()
            try:
                sys.set_int_max_str_digits(800)
                self.assertEqual(summarize(source, db).outputs["totals"], {"x": 0})
                sys.set_int_max_str_digits(640)
                with self.assertRaises(ReplayMiss):
                    summarize(source, db, replay_only=True)
                with self.assertRaises(ValueError):
                    summarize(source, db)
            finally:
                sys.set_int_max_str_digits(original)


if __name__ == "__main__":
    unittest.main()
