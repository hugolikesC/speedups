"""The compiler is used only when SPEEDUPS_BUILD_FASTROWS=1."""
from hashlib import sha256
from importlib import resources
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from types import ModuleType
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from speedups.fastrows import build, load

SUPPORTED = (sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
             and sys.platform in ("darwin", "linux")
             and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"))
NAME = "_fastrows" + (sysconfig.get_config_var("EXT_SUFFIX") or "")
REQUESTED = os.environ.get("SPEEDUPS_BUILD_FASTROWS") == "1"


class TestFastRowsPaths(unittest.TestCase):
    def test_packaged_source(self):
        source = resources.files("speedups").joinpath("rows.c").read_bytes()
        self.assertEqual(sha256(source).hexdigest(),
                         "2d19ac38428d860c4005cbb0317197750478818f99ee4e3d9134d4227ccae7cd")

    def test_unsupported_platform(self):
        with patch.object(sys, "platform", "unsupported"), self.assertRaises(RuntimeError):
            load("anything")

    @unittest.skipUnless(SUPPORTED, "requires regular CPython on macOS or Linux")
    def test_exact_filename_and_no_search(self):
        with TemporaryDirectory() as root, patch("subprocess.run", side_effect=AssertionError):
            path = Path(root) / NAME
            for bad in ("_fastrows", "_fastrows.py", "_fastrows.so", "_fastrows.abi3.so",
                        "other" + NAME, NAME + ".old"):
                with self.assertRaises(ValueError):
                    load(path.with_name(bad))
            with self.assertRaises(FileNotFoundError):
                load(path)
            path.mkdir()
            with self.assertRaises(ValueError):
                load(path)


@unittest.skipUnless(SUPPORTED and REQUESTED, "set SPEEDUPS_BUILD_FASTROWS=1 on a supported host")
class TestFastRowsBuild(unittest.TestCase):
    def test_checked_writer(self):
        with TemporaryDirectory(prefix="native rows ") as root:
            binary = build(root)
            self.assertEqual(binary, Path(root).resolve() / NAME)
            self.assertEqual(list(binary.parent.iterdir()), [binary])
            original = binary.read_bytes()
            with self.assertRaises(ValueError):
                build(root)
            self.assertEqual(binary.read_bytes(), original)

            prior = sys.path.copy()
            other = ModuleType("unrelated")
            aliases = {"_fastrows": other, "speedups._fastrows": other}
            with (patch.dict(sys.modules, aliases),
                  patch("subprocess.run", side_effect=AssertionError),
                  patch.object(resources, "files", side_effect=AssertionError)):
                make = load(binary)
                self.assertTrue(callable(load(str(binary))))
                with self.assertRaises(FileNotFoundError):
                    load(binary.parent / "missing" / NAME)
                self.assertEqual(sys.path, prior)
                for key in aliases:
                    self.assertIs(sys.modules[key], other)

            for invalid in (["a"], (1,), (b"a",)):
                with self.assertRaises(TypeError):
                    make(invalid)
            with self.assertRaises(ValueError):
                make(("a", "a"))
            names = ("\U00010000", "b", "\ud800\udc00", "a")
            values = (10**18, None, -10**18, "\0\udfff")
            obj = make(names)
            pairs = sorted(zip(names, values))
            expected = (json.dumps(pairs, separators=(",", ":")) + "\n").encode("ascii")
            answer = obj.encode(values)
            self.assertEqual(answer, expected)
            self.assertIs(type(answer), bytes)
            for bad, exc in ((list(values), TypeError), (values[:-1], ValueError),
                             ((0, None, True, "x"), TypeError),
                             ((1, 2, 3, -(10**18) - 1), ValueError)):
                with self.assertRaises(exc):
                    obj.encode(bad)
                self.assertEqual(obj.encode(values), expected)
            self.assertNotEqual(obj.encode((0,) * 4), expected)
            obj.clear()
            self.assertEqual(obj.encode(values), expected)
            self.assertEqual(answer, expected)

    def test_unavailable_compiler(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "out"
            with patch.dict(os.environ, CC=shlex.quote(str(Path(root) / "missing cc"))):
                with self.assertRaises(FileNotFoundError):
                    build(path)
            self.assertEqual(list(path.iterdir()), [])

    def test_competing_file_is_preserved(self):
        with TemporaryDirectory() as root:
            target = Path(root) / NAME

            def compete(command, **kwargs):
                Path(command[-1]).write_bytes(b"temporary output")
                target.write_bytes(b"other process")

            with (patch.dict(os.environ, SDKROOT=root),
                  patch("subprocess.run", side_effect=compete),
                  self.assertRaises(FileExistsError)):
                build(root)
            self.assertEqual(list(Path(root).iterdir()), [target])
            self.assertEqual(target.read_bytes(), b"other process")

    def test_zip_cli_then_load_without_source(self):
        with TemporaryDirectory(prefix="zip build ") as tmp:
            root = Path(tmp).resolve()
            out = root / "out"
            package = resources.files("speedups")
            for name, files in (("build.zip", ("fastrows.py", "rows.c")),
                                ("load.zip", ("fastrows.py",))):
                with ZipFile(root / name, "w") as archive:
                    archive.writestr("speedups/__init__.py", "")
                    for file in files:
                        archive.writestr("speedups/" + file, package.joinpath(file).read_bytes())

            env = dict(os.environ, PYTHONPATH=str(root / "build.zip"))
            cli = subprocess.run([sys.executable, "-B", "-s", "-m", "speedups.fastrows", str(out)],
                                 env=env, cwd=root, check=True, text=True, capture_output=True)
            self.assertEqual(cli.stdout, str(out / NAME) + "\n")

            (root / "_fastrows.py").write_text("raise AssertionError('unrequested import')\n")
            env.update(PYTHONPATH=str(root / "load.zip"), CC=str(root / "missing"))
            snippet = ("from speedups.fastrows import load\n"
                       "import sys\n"
                       "writer = load(sys.argv[1])(('b', 'a'))\n"
                       "sys.stdout.buffer.write(writer.encode((3, None)))")
            result = subprocess.run([sys.executable, "-B", "-s", "-c", snippet, str(out / NAME)],
                                    env=env, cwd=root, check=True, capture_output=True)
            self.assertEqual(result.stdout, b'[["a",null],["b",3]]\n')


if __name__ == "__main__":
    unittest.main()
