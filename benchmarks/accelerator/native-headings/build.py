"""Compile the local source into an empty directory with this interpreter's toolchain."""
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig


def build(dest):
    if (sys.implementation.name != "cpython" or not (3, 10) <= sys.version_info[:2] <= (3, 15)
            or sysconfig.get_config_var("Py_GIL_DISABLED") or sysconfig.get_config_var("Py_DEBUG")
            or sys.platform not in ("darwin", "linux")):
        raise SystemExit("Use regular GIL CPython 3.10 through 3.15 on macOS or Linux.")
    if dest.is_symlink():
        raise SystemExit("Destination must be a real directory.")
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise SystemExit("Supply an empty destination directory.")
    source = Path(__file__).resolve().with_name("fastheadings.c")
    output = dest.resolve() / ("_fastheadings" + sysconfig.get_config_var("EXT_SUFFIX"))
    cmd = shlex.split(sysconfig.get_config_var("LDSHARED"))
    if sys.platform == "darwin":
        sdk = subprocess.check_output(["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True)
        cmd.extend(["-isysroot", sdk.strip()])
    headers = dict.fromkeys(sysconfig.get_path(k) for k in ("include", "platinclude"))
    subprocess.run([*cmd, "-std=c11", "-O3", "-DNDEBUG", "-fPIC", "-fvisibility=hidden",
                    *("-I" + h for h in headers), str(source), "-o", str(output)], check=True)
    print(output)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -IBS build.py DEST")
    build(Path(sys.argv[1]))
