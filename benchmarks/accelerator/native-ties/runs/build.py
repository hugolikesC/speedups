"""Compile _rankruns for this interpreter with its configured C compiler."""

from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig


def build():
    if sys.implementation.name != "cpython" or sys.version_info < (3, 10):
        raise RuntimeError("Use CPython 3.10 or later")
    cfg = sysconfig.get_config_var
    if cfg("Py_GIL_DISABLED") or sys.platform not in ("darwin", "linux"):
        raise RuntimeError("Use GIL-enabled CPython on macOS or Linux")
    root = Path(__file__).resolve().parent
    output = root / ("_rankruns" + cfg("EXT_SUFFIX"))
    shared = ["-bundle", "-undefined", "dynamic_lookup"] if sys.platform == "darwin" else ["-shared"]
    command = [
        *shlex.split(cfg("CC")), *shared, "-fPIC", "-std=c11", "-O3", "-Wall", "-Wextra",
        "-I", sysconfig.get_path("include"), "-I", sysconfig.get_path("platinclude"),
        str(root / "rankruns.c"), "-o", str(output),
    ]
    subprocess.run(command, check=True)
    print("Built", output.name)


if __name__ == "__main__":
    build()
