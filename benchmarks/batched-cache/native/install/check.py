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
from importlib import import_module
import sys
from pathlib import Path
method = sys.argv[2]
run = import_module("speedups_" + method).run
ext = import_module(f"speedups_{method}._{method}")
if Path(ext.__file__).resolve() != Path(sys.argv[1]).resolve():
    raise SystemExit("unexpected extension location")
if {"_chain", "chain", "_trim", "trim", "speedups"} & sys.modules.keys():
    raise SystemExit("unexpected top-level module loaded")
if list(run(len, [["x", "long", "x"], ["long"]], 1)) != [[1, 4, 1], [4]]:
    raise SystemExit("unexpected output")
"""


class LocalBuild(unittest.TestCase):
    method = "chain"
    flags = ()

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
        return self.child("-I", HERE / "local.py", *self.flags, self.output.name, **options)

    def test_package(self):
        self.assertEqual(Path(self.invoke().strip()).resolve(), self.output.resolve())
        package = self.output / f"speedups_{self.method}"
        wrapper = package / "__init__.py"
        extension = package / ("_" + self.method + sysconfig.get_config_var("EXT_SUFFIX"))
        self.assertEqual(list(self.output.iterdir()), [package])
        self.assertEqual(set(package.iterdir()), {wrapper, extension})
        original = (HERE.parent / self.method / f"{self.method}.py").read_bytes()
        self.assertEqual(wrapper.read_bytes(), original.replace(b"from _", b"from ._"))
        # Put unrelated top-level modules before the package on the import path.
        for name in ("chain", "_chain", "trim", "_trim", "speedups"):
            (self.cwd / (name + ".py")).write_text("raise ImportError('wrong module')\n")
        path = os.pathsep.join(map(str, (self.cwd, self.output)))
        self.child("-S", "-c", CHECK_IMPORT, extension, self.method, PYTHONPATH=path)
        lines = self.child("-S", HERE / "example.py", *self.flags, PYTHONPATH=path).splitlines()
        self.assertEqual(lines, ["['Order sent', 'Order paid', 'Order sent']", "[]",
                                 "['Order sent', 'Order paid']"])
        self.invoke(success=False)
        self.child("-S", "-c", CHECK_IMPORT, extension, self.method, PYTHONPATH=path)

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
        source = self.cwd / self.method
        install.mkdir()
        source.mkdir()
        helper = install / "local.py"
        helper.write_bytes((HERE / "local.py").read_bytes())
        files = ("build.py", f"{self.method}.c", f"{self.method}.py")
        for bad in files:
            # Only the selected file differs from the pinned version.
            for name in files:
                path = source / name
                if name == bad:
                    path.write_bytes(b"# different source")
                else:
                    path.symlink_to(HERE.parent / self.method / name)
            failure = subprocess.run([sys.executable, "-I", "-B", helper, *self.flags, self.output],
                                     cwd=self.cwd, capture_output=True)
            self.assertNotEqual(failure.returncode, 0)
            self.assertIn(f"source mismatch for {bad}".encode(), failure.stderr)
            self.assertFalse(self.output.exists())
            for name in files:
                (source / name).unlink()

    def test_invalid_artifact(self):
        # A pretend compiler writes an unusable file and exits successfully.
        stub = "import pathlib, sys; pathlib.Path(sys.argv[-1]).touch()"
        fake = shlex.join([sys.executable, "-I", "-B", "-c", stub])
        self.invoke(success=False, CC=fake)
        self.assertFalse(self.output.exists())

    def test_failed_compilation(self):
        self.invoke(success=False, CC="missing-compiler-for-local-package-check")
        self.assertFalse(self.output.exists())


class TrimBuild(LocalBuild):
    method = "trim"
    flags = ("--method", "trim")


class SideBySide(unittest.TestCase):
    def test_independent_builds(self):
        with TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            outputs = []
            for method in ("chain", "trim"):
                # Each private layout contains only the selected source directory.
                root = cwd / method
                (root / "install").mkdir(parents=True)
                (root / method).symlink_to(HERE.parent / method)
                helper = root / "install" / "local.py"
                helper.write_bytes((HERE / "local.py").read_bytes())
                output = root / "runtime"
                subprocess.run([sys.executable, "-I", "-B", helper, "--method", method, output],
                               cwd=cwd, check=True, stdout=subprocess.PIPE)
                outputs.append(str(output))
            code = """
from speedups_chain import run as chain
from speedups_trim import run as trim
if chain is trim:
    raise SystemExit("unexpected alias")
for run in (chain, trim):
    if list(run(str.upper, [["x", "y", "x"]], 1)) != [["X", "Y", "X"]]:
        raise SystemExit("unexpected result")
"""
            env = {**os.environ, "PYTHONPATH": os.pathsep.join(outputs)}
            subprocess.run([sys.executable, "-S", "-B", "-c", code], cwd=cwd, env=env, check=True)


if __name__ == "__main__":
    unittest.main()
