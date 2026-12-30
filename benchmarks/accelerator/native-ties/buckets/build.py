"""Build this extension with the current CPython on macOS or a Unix host."""
from pathlib import Path
import os
import shlex
import subprocess
import sys
import sysconfig
import tempfile


def build():
    if sys.implementation.name != "cpython" or sys.version_info < (3, 10):
        raise SystemExit("Use CPython 3.10 or later")
    if sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise SystemExit("Use a standard GIL-enabled build")
    base = Path(__file__).resolve().parent
    output = "_rankbuckets" + sysconfig.get_config_var("EXT_SUFFIX")
    command = shlex.split(sysconfig.get_config_var("LDSHARED"))
    command.extend(("-O3", "-Wall", "-Wextra", "-Werror", "-std=c11", "-fPIC",
                    "-fno-strict-aliasing", "-I" + sysconfig.get_path("include")))
    with tempfile.TemporaryDirectory(dir=base) as build_dir:
        target = Path(build_dir) / output
        subprocess.run([*command, "rankbuckets.c", "-o", str(target)], cwd=base, check=True,
                       env=dict(os.environ, TMPDIR=build_dir))
        target.replace(base / output)
    print(output)


if __name__ == "__main__":
    build()
