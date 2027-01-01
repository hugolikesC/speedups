"""Build a CPython 3.10+ stable-ABI module around a local StepFast library."""
from argparse import ArgumentParser
import os
from pathlib import Path
from shlex import split
from shutil import copyfile
from subprocess import check_output, run
import sys
import sysconfig

HERE = Path(__file__).resolve().parent


def build(library, dest):
    if sys.implementation.name != "cpython" or sys.version_info < (3, 10):
        raise ValueError("use CPython 3.10 or later")
    if sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise ValueError("use the standard GIL-enabled build for this ABI")
    if sys.platform == "darwin":
        name = "libstepfast.dylib"
        link = ["-bundle", "-undefined", "dynamic_lookup", "-Wl,-rpath,@loader_path"]
        if os.uname().machine == "arm64":
            link.append("-mmacosx-version-min=11.0")
    elif sys.platform == "linux":
        name = "libstepfast.so"
        link = ["-shared", "-fPIC", "-Wl,-rpath,$ORIGIN"]
    else:
        raise ValueError("this recipe supports macOS and Linux")
    if not library.is_file():
        raise FileNotFoundError(library)
    dest.mkdir(exist_ok=True, parents=True)
    if any(dest.iterdir()):
        raise ValueError("use an empty output folder")
    copyfile(HERE.parent / "stepfast.py", dest / "stepfast.py")
    target = dest / name
    copyfile(library, target)
    if sys.platform == "darwin":
        identity = "@rpath/" + name
        if identity not in check_output(["otool", "-D", target], text=True).splitlines()[1:]:
            run(["install_name_tool", "-id", identity, target], check=True)
            run(["codesign", "--force", "--sign", "-", target], check=True)
    extension = dest / "stepfast_native.abi3.so"
    cc = split(os.environ.get("CC", "cc"))
    run([*cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-O3",
         "-isystem", sysconfig.get_path("include"), *link,
         "-o", extension, HERE / "binding.c", "-L" + str(dest), "-lstepfast"], check=True)
    if sys.platform == "darwin":
        for binary in (target, extension):
            run(["codesign", "--verify", binary], check=True)
    return extension


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--library", required=True, type=Path)
    cli.add_argument("--dest", required=True, type=Path)
    arg = cli.parse_args()
    print(build(arg.library.resolve(), arg.dest.resolve()))
