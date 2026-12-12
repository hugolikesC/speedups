"""Exercise a local package build in temporary directories from an unrelated cwd."""
import os
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
CHECK_IMPORT = """
import sys
from pathlib import Path
from speedups_chain import run
import speedups_chain._chain as ext
if Path(ext.__file__).resolve() != Path(sys.argv[1]).resolve():
    raise SystemExit("unexpected extension location")
if {"_chain", "chain", "speedups"} & sys.modules.keys():
    raise SystemExit("unexpected top-level module loaded")
if list(run(len, [["x", "long", "x"], ["long"]], 1)) != [[1, 4, 1], [4]]:
    raise SystemExit("unexpected output")
"""


class LocalBuild(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)
        self.output = self.cwd / "trial package"

    def child(self, *args, success=True, **env):
        proc = subprocess.run([sys.executable, "-B", *args], cwd=self.cwd,
                              env={**os.environ, **env}, text=True, capture_output=True)
        self.assertEqual(proc.returncode == 0, success, proc.stderr)
        return proc.stdout

    def invoke(self, **options):
        return self.child("-I", HERE / "local.py", self.output.name, **options)

    def test_package(self):
        self.assertEqual(Path(self.invoke().strip()).resolve(), self.output.resolve())
        package = self.output / "speedups_chain"
        wrapper = package / "__init__.py"
        extension = package / ("_chain" + sysconfig.get_config_var("EXT_SUFFIX"))
        self.assertEqual(list(self.output.iterdir()), [package])
        self.assertEqual(set(package.iterdir()), {wrapper, extension})
        original = (HERE.parent / "chain" / "chain.py").read_bytes()
        self.assertEqual(wrapper.read_bytes(), original.replace(b"from _chain ", b"from ._chain "))
        # Put unrelated top-level modules before the package on the import path.
        for name in ("chain", "_chain", "speedups"):
            (self.cwd / (name + ".py")).write_text("raise ImportError('wrong module')\n")
        path = os.pathsep.join(map(str, (self.cwd, self.output)))
        self.child("-S", "-c", CHECK_IMPORT, extension, PYTHONPATH=path)
        lines = self.child("-S", HERE / "example.py", PYTHONPATH=path).splitlines()
        self.assertEqual(lines, ["['Order sent', 'Order paid', 'Order sent']", "[]",
                                 "['Order sent', 'Order paid']"])
        self.invoke(success=False)
        self.child("-S", "-c", CHECK_IMPORT, extension, PYTHONPATH=path)

    def test_existing_paths(self):
        self.output.mkdir()
        self.invoke(success=False)
        self.assertEqual(list(self.output.iterdir()), [])
        self.output.rmdir()
        self.output.write_bytes(b"keep")
        self.invoke(success=False)
        self.assertEqual(self.output.read_bytes(), b"keep")
        self.output.unlink()
        target = self.cwd / "absent"
        self.output.symlink_to(target)
        self.invoke(success=False)
        self.assertTrue(self.output.is_symlink())
        self.assertFalse(target.exists())

    def test_source_mismatch(self):
        install = self.cwd / "install"
        source = self.cwd / "chain"
        install.mkdir()
        source.mkdir()
        helper = install / "local.py"
        helper.write_bytes((HERE / "local.py").read_bytes())
        (source / "build.py").write_bytes(b"# different helper")
        failure = subprocess.run([sys.executable, "-I", "-B", helper, self.output],
                                 cwd=self.cwd, capture_output=True)
        self.assertNotEqual(failure.returncode, 0)
        self.assertIn(b"source mismatch for build.py", failure.stderr)
        self.assertFalse(self.output.exists())

    def test_invalid_artifact(self):
        # A pretend compiler writes an unusable file and exits successfully.
        stub = "import pathlib, sys; pathlib.Path(sys.argv[-1]).touch()"
        fake = shlex.join([sys.executable, "-I", "-B", "-c", stub])
        self.invoke(success=False, CC=fake)
        self.assertFalse(self.output.exists())

    def test_failed_compilation(self):
        self.invoke(success=False, CC="missing-compiler-for-local-package-check")
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
