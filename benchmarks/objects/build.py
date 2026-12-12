"""Explicit, local build of _fastobjects for this CPython interpreter."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig
import tempfile


def build(method: str, directory: str | Path) -> Path:
    """Write a single extension to a new or empty directory. Return its absolute path."""
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sys.platform not in ("darwin", "linux")
            or sysconfig.get_config_var("Py_GIL_DISABLED") in (1, "1")):
        raise RuntimeError("requires a GIL-enabled CPython 3.10+ build on macOS or Linux")

    root = Path(directory).resolve()
    root.mkdir(exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("choose an empty output directory")

    if method not in ("A", "B", "E"):
        raise ValueError("expected A, B or E")
    source = Path(__file__).resolve().parent / method / "objects.c"
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    if not suffix or not source.is_file():
        raise RuntimeError("missing CPython extension suffix or objects.c")
    target = root / ("_fastobjects" + suffix)
    includes = {sysconfig.get_path(k) for k in ("include", "platinclude")}
    if not any(p and (Path(p) / "Python.h").is_file() for p in includes):
        raise RuntimeError("missing Python.h for this interpreter")
    cc = shlex.split(os.environ.get("CC") or sysconfig.get_config_var("CC") or "cc")
    if sys.platform == "darwin":
        sdk = os.environ.get("SDKROOT") or subprocess.check_output(
            ["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True
        ).strip()
        link = ["-isysroot", sdk, "-bundle", "-undefined", "dynamic_lookup"]
    else:
        link = ["-shared"]
    flags = ["-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-Wall", "-Wextra"]
    flags.extend("-I" + p for p in sorted(filter(None, includes)))

    with tempfile.TemporaryDirectory(prefix="build-", dir=root) as stage:
        output = Path(stage) / target.name
        subprocess.run([*cc, *flags, *link, str(source), "-o", str(output)],
                       check=True, cwd=stage, env=dict(os.environ, TMPDIR=stage))
        # Publish only a complete file. A competing file creation must not be overwritten.
        os.link(output, target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=("A", "B", "E"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(build(args.method, args.directory))
