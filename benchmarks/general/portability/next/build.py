"""Build the local CPython extension outside the source tree."""
from argparse import ArgumentParser
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig


def build(directory):
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sys.platform not in ("darwin", "linux")
            or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise RuntimeError("use a regular CPython 3.10+ build on macOS or Linux")
    directory.mkdir(parents=True, exist_ok=True)
    if any(directory.iterdir()):
        raise ValueError("supply a new empty directory")
    target = directory / ("_portbulk" + sysconfig.get_config_var("EXT_SUFFIX"))
    link = ["-bundle", "-undefined", "dynamic_lookup"] if sys.platform == "darwin" else ["-shared"]
    includes = ["-I" + sysconfig.get_path(name) for name in ("include", "platinclude")]
    subprocess.run([*shlex.split(sysconfig.get_config_var("CC")), "-std=c11", "-O3",
                    "-fPIC", *includes, *link, str(Path(__file__).with_name("native.c")),
                    "-o", str(target)], check=True)
    return target


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(build(parser.parse_args().directory.resolve()))
