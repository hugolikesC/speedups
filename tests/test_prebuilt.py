"""Keep the fast path for prebuilt engines independent of compilers and build modules."""
from importlib.machinery import EXTENSION_SUFFIXES
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


from speedups.prebuilt import load_queries, load_rows


SUPPORTED = (sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
             and sys.platform in ("darwin", "linux")
             and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"))
REQUESTED = (os.environ.get("SPEEDUPS_BUILD_FASTQUERIES") == "1" and
             os.environ.get("SPEEDUPS_BUILD_FASTROWS") == "1")


class PrebuiltTests(unittest.TestCase):
    def test_reject_unsupported(self):
        for load in (load_queries, load_rows):
            for attr, value in (("abiflags", "t"), ("platform", "unsupported")):
                with patch.object(sys, attr, value, create=True), self.assertRaises(RuntimeError):
                    load("nowhere")

    @unittest.skipUnless(SUPPORTED, "needs a supported CPython")
    def test_filename_and_type(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for load, stem in ((load_rows, "_fastrows"), (load_queries, "_fastqueries")):
                filename = stem + EXTENSION_SUFFIXES[0]
                with self.assertRaises(FileNotFoundError):
                    load(folder / filename)
                with self.assertRaises(TypeError):
                    load(os.fsencode(filename))
                for name in (stem + ".so", stem + ".py", "other", filename + ".bak"):
                    with self.assertRaises(ValueError):
                        load(folder / name)
                empty = folder / (filename + ".txt")
                empty.touch()
                path = folder / filename
                path.symlink_to(empty)
                with self.assertRaises(ValueError):
                    load(path)
                path.unlink()
                path.mkdir()
                with self.assertRaises(ValueError):
                    load(path)

    @unittest.skipUnless(SUPPORTED and REQUESTED, "requires both explicitly enabled native builds")
    def test_both_in_fresh_interpreter(self):
        import speedups
        from speedups import fastqueries, fastrows
        # The import location may be a directory or an archive.
        location = str(Path(speedups.__file__).parent.parent)
        with TemporaryDirectory(prefix="fresh load ") as tmp:
            folder = Path(tmp)
            q = fastqueries.build(folder / "q")
            r = fastrows.build(folder / "r")
            with self.assertRaises(ValueError):
                load_queries(r)
            with self.assertRaises(ValueError):
                load_rows(q)
            program = r"""
import sys
sys.path.insert(0, sys.argv[1])
paths = sys.path.copy()
previous = set(sys.modules)
from speedups.prebuilt import load_queries, load_rows
aliases = {f'speedups._fast{k}': object() for k in ('rows', 'queries')}
sys.modules.update(aliases)
for _ in range(2):
    make = load_queries(sys.argv[2])
    rows = load_rows(sys.argv[3])
    engine = make((4, 7, 1), 4, lambda q, read, ask: read(q) if q < 3 else ask(ask(2)))
    answer = rows(('a',)).encode(engine.apply({2: 0}, (3,)))
    assert answer == b'[["a",4]]\n', answer
    assert all(sys.modules[k] is v for k, v in aliases.items())
assert sys.path == paths
unexpected = {'speedups.fastrows', 'speedups.fastqueries', 'subprocess', 'sysconfig', 'pathlib'}
assert not (unexpected & (set(sys.modules) - previous))
"""
            subprocess.run([sys.executable, "-I", "-B", "-S", "-bb", "-c", program,
                            location, str(q), str(r)], check=True, cwd=tmp)


if __name__ == "__main__":
    unittest.main()
