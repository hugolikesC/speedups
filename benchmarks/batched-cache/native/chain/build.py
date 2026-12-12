"""Explicit local build from the running interpreter's headers, no downloads."""
import argparse
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import sysconfig


def build(destination):
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise RuntimeError("use a GIL-enabled CPython 3.10+ interpreter")
    source = Path(__file__).with_name("chain.c").resolve()
    destination = Path(destination).resolve()
    target = destination / ("_chain" + sysconfig.get_config_var("EXT_SUFFIX"))
    if target.exists():
        raise FileExistsError("use a fresh output directory")
    destination.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    command = shlex.split(env.get("CC") or sysconfig.get_config_var("CC") or "cc")
    command.extend(["-std=c11", "-O3", "-Wall", "-Wextra", "-fPIC"])
    for folder in dict.fromkeys(sysconfig.get_path(k) for k in ("include", "platinclude")):
        if folder:
            command.extend(["-I", folder])
    if sys.platform == "darwin":
        if not env.get("SDKROOT"):
            env["SDKROOT"] = subprocess.check_output(
                ["xcrun", "--show-sdk-path"], text=True).strip()
        command.extend(["-arch", platform.machine(), "-bundle", "-undefined", "dynamic_lookup"])
    elif sys.platform.startswith("linux"):
        command.append("-shared")
    else:
        raise RuntimeError("this build helper targets macOS and Linux")
    command.extend([str(source), "-o", str(target)])
    subprocess.run(command, cwd=destination, env=env, check=True)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    print(build(parser.parse_args().output_dir))
