"""Build the optional _invoke helper in a local directory."""

import argparse
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import sysconfig


def build(output):
    if (platform.python_implementation() != "CPython" or sys.version_info < (3, 10)
            or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise RuntimeError("use ordinary GIL-enabled CPython 3.10+")
    out = Path(output).resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().with_name("invoke.c")
    binary = out / ("_invoke" + sysconfig.get_config_var("EXT_SUFFIX"))
    command = shlex.split(sysconfig.get_config_var("LDSHARED"))
    command.extend(("-std=c11", "-Wall", "-Wextra", "-O3", "-fPIC"))
    for name in ("include", "platinclude"):
        command.extend(("-I", sysconfig.get_path(name)))
    if sys.platform == "darwin" and not os.environ.get("SDKROOT"):
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        command.extend(("-isysroot", sdk))
    subprocess.run([*command, str(source), "-o", str(binary)], check=True)
    return binary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    print(build(parser.parse_args().output))
