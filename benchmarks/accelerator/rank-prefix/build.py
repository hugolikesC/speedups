"""Compile _fanout for a regular macOS or Linux CPython interpreter."""

import argparse
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig


def build(out):
    if sys.implementation.name != "cpython" or sys.version_info < (3, 10):
        raise RuntimeError("Use CPython 3.10 or later")
    cfg = sysconfig.get_config_var
    if cfg("Py_GIL_DISABLED") or sys.platform not in ("darwin", "linux"):
        raise RuntimeError("Use GIL-enabled CPython on macOS or Linux")
    source = Path(__file__).resolve().with_name("fanout.c")
    out.mkdir(parents=True, exist_ok=True)
    output = out / ("_fanout" + cfg("EXT_SUFFIX"))
    shared = ["-bundle", "-undefined", "dynamic_lookup"] if sys.platform == "darwin" else ["-shared"]
    cmd = [
        *shlex.split(cfg("CC")), *shared, "-fPIC", "-std=c11", "-O3", "-Werror", "-Wall", "-Wextra",
        "-I", sysconfig.get_path("include"), "-I", sysconfig.get_path("platinclude"),
        str(source), "-o", str(output),
    ]
    subprocess.run(cmd, check=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    print(build(parser.parse_args().out).name)
