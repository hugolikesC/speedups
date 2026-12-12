"""Explicit local build of _fastqueries. Nothing compiles on import."""

import argparse
import os
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory


def build(directory: str | Path) -> Path:
    """Compile for this interpreter into a new or empty directory."""
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sys.platform not in ("linux", "darwin")
            or sysconfig.get_config_var("Py_GIL_DISABLED") in (1, "1")):
        raise RuntimeError("requires GIL-enabled CPython 3.10+ on macOS or Linux")
    root = Path(directory).resolve()
    root.mkdir(exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("choose a new or empty directory")
    source = Path(__file__).resolve().with_name("queries.c")
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    if not suffix or not source.is_file():
        raise RuntimeError("missing CPython extension suffix or queries.c")
    target = root / ("_fastqueries" + suffix)
    includes = {sysconfig.get_path(k) for k in ("include", "platinclude")}
    if not any(p and (Path(p) / "Python.h").is_file() for p in includes):
        raise RuntimeError("missing headers for this interpreter")
    cc = shlex.split(os.environ.get("CC") or sysconfig.get_config_var("CC") or "cc")
    if not cc:
        raise RuntimeError("empty compiler command")
    flags = ["-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-Wall", "-Wextra"]
    flags.extend("-I" + p for p in sorted(filter(None, includes)))
    if sys.platform == "darwin":
        sdk = os.environ.get("SDKROOT") or subprocess.check_output(
            ["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True).strip()
        flags.extend(["-isysroot", sdk, "-bundle", "-undefined", "dynamic_lookup"])
    else:
        flags.append("-shared")
    with TemporaryDirectory(dir=root) as tmp:
        output = Path(tmp) / target.name
        subprocess.run([*cc, *flags, str(source), "-o", str(output)],
                       cwd=tmp, env=dict(os.environ, TMPDIR=tmp), check=True,
                       stdout=sys.stderr)
        os.link(output, target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(build(parser.parse_args().directory))
