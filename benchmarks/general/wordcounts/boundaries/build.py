"""Compile the optional extension in a new directory using the running Python."""
import argparse
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig


def build(target):
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sys.platform not in ("linux", "darwin")
            or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise RuntimeError("use GIL CPython 3.10+ on macOS or Linux")
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        raise ValueError("expected an empty build directory")
    out = target / ("_fastdiff" + sysconfig.get_config_var("EXT_SUFFIX"))
    compiler = shlex.split(sysconfig.get_config_var("CC"))
    linking = ["-bundle", "-undefined", "dynamic_lookup"] if sys.platform == "darwin" else ["-shared"]
    includes = ["-I" + sysconfig.get_path(k) for k in ("include", "platinclude")]
    subprocess.run([*compiler, "-std=c11", "-O3", "-fPIC", *includes, *linking,
                    str(Path(__file__).with_name("fastdiff.c")), "-o", str(out)], check=True)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    print(build(parser.parse_args().target.resolve()))
