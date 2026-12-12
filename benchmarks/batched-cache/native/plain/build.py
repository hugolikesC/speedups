"""Build a local optional extension in a designated directory."""
import argparse
import os
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().with_name("flat.c")
    binary = output / ("_flat" + sysconfig.get_config_var("EXT_SUFFIX"))
    compiler = shlex.split(sysconfig.get_config_var("LDSHARED"))
    command = [*compiler, "-std=c11", "-Wall", "-Wextra", "-O3", "-fPIC"]
    for p in ("include", "platinclude"):
        command.extend(("-I", sysconfig.get_path(p)))
    if sys.platform == "darwin" and not os.environ.get("SDKROOT"):
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        command.extend(("-isysroot", sdk))
    subprocess.run([*command, str(source), "-o", str(binary)], check=True)
    return binary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    print(build(parser.parse_args().output))
