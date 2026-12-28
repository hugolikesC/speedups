"""Equivalence of prefix reuse and individual pathlib resolutions."""
import gc
import os
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from weakref import ref

from speedups.pathindex import PathIndex


def result(call):
    try:
        return call()
    except (ValueError, OSError, RuntimeError) as exc:
        return type(exc)


def reference(root, base, link):
    path = (base / link).resolve()
    return path.is_relative_to(root) and path.exists()


class PathIndexTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / "project"
        for d in ("src/lib", "pages/draft", "papers", "other/build", "世界"):
            (self.root / d).mkdir(parents=True)
        for target in ("src/lib/one.py", "present", "pages/draft/plan.md", "papers/result",
                       "other/build/BUILD", "世界/先", "name #1", "café", "file%20name"):
            (self.root / target).write_bytes(b"ok")
        (self.home / "outside").write_bytes(b"out")
        self.index = PathIndex(self.root)

    def compare(self, base, link):
        expected = result(lambda: reference(self.root, base, link))
        actual = result(lambda: self.index.contains(base, link))
        self.assertIs(actual, expected, (base, link))

    def test_equivalence(self):
        for d in ("pages", "pages/draft", "pages/./draft", "papers", ".", "src/../papers",
                  "absent", "present", "../project", ".."):
            for link in (
                    "", ".", "..", "././", "../", "absent", "draft/../", "../../outside",
                    "absent/../present", "absent/.././../present", "present/../present",
                    "present//child", "/no-such-test-subdirectory", "name #1", "café",
                    "file%20name", "../世界/先", "./src//lib//one.py", "../src/lib/one.py",
                    str(self.home / "outside"), str(self.root / "present"), "x" * 512,
                    "pages/draft/plan.md", "pages/draft/plan.md/", "abc\0def", "src/lib/"):
                self.compare(self.root / d, link)

    def test_links(self):
        if not hasattr(os, "symlink"):
            self.skipTest("symlinks unavailable")
        try:
            for name, target in (("alias", "src/lib"), ("dangling", "not-here"),
                                 ("escape", ".."), ("loop", "loop"), ("source", "src")):
                (self.root / name).symlink_to(target, target_is_directory=True)
            (self.root / "filelink").symlink_to("present")
        except OSError:
            self.skipTest("the test directory does not permit symlinks")
        for link in ("alias/one.py", "alias/../../present", "escape/outside",
                     "escape/project/present", "alias/../lib/one.py", "filelink",
                     "dangling", "dangling/../present", "loop", "loop/../present"):
            self.compare(self.root, link)
        rng = Random(84261)
        names = ("src", "lib", "pages", "alias", "escape", "project", "source",
                 "loop", "dangling", "present", "outside", "", ".", "..", "one.py", "世界")
        for _ in range(1000):
            link = "/".join(rng.choices(names, k=rng.randint(1, 6)))
            base = self.root / rng.choice((".", "src", "src/lib", "source", "alias"))
            self.compare(base, link)

    def test_refresh_and_isolation(self):
        key = "temporary"
        self.assertFalse(self.index.contains(self.root, key))
        (self.root / key).touch()
        second = PathIndex(self.root)
        self.assertTrue(second.contains(self.root, key))
        self.index.clear()
        self.assertTrue(self.index.contains(self.root, key))
        (self.root / key).unlink()
        self.index.clear()
        self.assertFalse(self.index.contains(self.root, key))
        with self.assertRaises(NotADirectoryError):
            PathIndex(self.root / "present")
        with self.assertRaises(ValueError):
            self.index.contains(Path("."), "file")
        with self.assertRaises(TypeError):
            self.index.contains(self.root, b"path")
        with self.assertRaises(TypeError):
            self.index.contains(str(self.root), "path")

    @unittest.skipUnless(os.name == "posix", "POSIX fast path only")
    def test_shared_observations(self):
        seen = []
        original = os.lstat

        def count(path, *args, **kwargs):
            seen.append(str(path))
            return original(path, *args, **kwargs)

        with patch("speedups.pathindex.os.lstat", count):
            for _ in range(12):
                self.assertTrue(self.index.contains(self.root, "src/lib/one.py"))
                self.assertTrue(self.index.contains(self.root / "src", "lib/one.py"))
                self.assertFalse(self.index.contains(self.root, "src/lib/missing"))
        self.assertEqual(seen, [str(self.root / f) for f in
                                ("src", "src/lib", "src/lib/one.py", "src/lib/missing")])
        previous = ref(self.index._start)
        self.index.clear()
        gc.collect()
        self.assertIsNone(previous())


if __name__ == "__main__":
    unittest.main()
