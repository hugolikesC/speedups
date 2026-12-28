"""Explicitly compile scanner.c for the running CPython into a local directory."""

import argparse
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory


def build(directory, *, sanitize=False):
    """Build and return a new _bytewalk library for a trusted destination."""
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sys.platform not in ("darwin", "linux")
            or sysconfig.get_config_var("Py_GIL_DISABLED")
            or sysconfig.get_config_var("Py_DEBUG")):
        raise RuntimeError("use release GIL CPython 3.10+ on macOS or Linux")
    output = Path(directory).resolve()
    output.mkdir(parents=True, exist_ok=True)
    name = "_bytewalk" + sysconfig.get_config_var("EXT_SUFFIX")
    target = output / name
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    source = Path(__file__).resolve().with_name("scanner.c")
    includes = dict.fromkeys(sysconfig.get_path(x) for x in ("include", "platinclude"))
    command = shlex.split(os.environ.get("CC") or "cc")
    command.extend(["-std=c11", "-fPIC", "-Wall", "-Wextra", "-DNDEBUG"])
    command.extend("-I" + path for path in includes)
    if sys.platform == "darwin":
        command.extend(["-arch", platform.machine(), "-bundle", "-undefined", "dynamic_lookup"])
    else:
        command.append("-shared")
    if sanitize:
        command.extend(["-O1", "-g", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", "-fno-omit-frame-pointer"])
    else:
        command.append("-O3")
    with TemporaryDirectory(dir=output) as temp:
        library = Path(temp) / name
        subprocess.run([*command, str(source), "-o", str(library)], check=True)
        os.link(library, target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--sanitize", action="store_true")
    args = parser.parse_args()
    print(build(args.directory, sanitize=args.sanitize))
