"""Build a local CPython extension for macOS. No installation or network access."""
from argparse import ArgumentParser
from pathlib import Path
from shlex import split
from subprocess import run
import os
import sys
import sysconfig

HERE=Path(__file__).resolve().parent


def build(destination):
    if sys.platform!="darwin" or sys.implementation.name!="cpython" or sys.version_info<(3,10):
        raise ValueError("use macOS and CPython 3.10 or later")
    if sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise ValueError("use a GIL-enabled interpreter")
    destination.mkdir(parents=True,exist_ok=True)
    path=destination/("direct_launch"+sysconfig.get_config_var("EXT_SUFFIX"))
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    cc=split(os.environ.get("CC","cc"))
    run([*cc,"-std=c11","-fPIC","-O3","-Wall","-Wextra","-Werror",
         "-isystem",sysconfig.get_path("include"),"-bundle","-undefined","dynamic_lookup",
         HERE/"launch.c","-o",path],check=True)
    run(["codesign","--verify","--strict",path],check=True)
    print(path)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("destination",type=Path)
    build(cli.parse_args().destination.resolve())
