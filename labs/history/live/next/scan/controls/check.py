"""Check both C controls with the adjacent scanner's shared test suite."""

import argparse
import os
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", required=True,
                        help="build both variants in a temporary directory")
    parser.add_argument("--sanitize", action="store_true", help="also run ASan/UBSan checks")
    args = parser.parse_args()

    sys.path.insert(0, str(HERE.parent))
    from scanner import Scanner
    suite = runpy.run_path(str(HERE.parent / "check.py"))
    source = HERE / "direct.c"
    cc = shlex.split(os.environ.get("CC", "cc"))
    base = [*cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic"]
    if sys.platform == "darwin":
        shared, suffix = "-dynamiclib", ".dylib"
    else:
        shared, suffix = "-shared", ".so"

    with TemporaryDirectory() as temporary:
        build = Path(temporary)
        for name, extra in (("one", []), ("two", ["-DTWO_PASSES"])):
            library = build / (name + suffix)
            subprocess.run([*base, *extra, "-O3", "-fPIC", shared, source, "-o", library],
                           cwd=build, check=True)
            scanner = Scanner(library)
            if scanner.backend != "portable":
                raise AssertionError("expected no explicit NEON")
            print(f"{name}-pass source")
            suite["test"](scanner)
            if args.sanitize:
                exe = build / (name + "-checked")
                subprocess.run([*base, *extra, "-O2", "-g", "-fsanitize=address,undefined",
                                "-fno-sanitize-recover=all", "-fno-omit-frame-pointer",
                                source, "-x", "c", "-", "-o", exe],
                               input=suite["_NATIVE"].encode("ascii"), cwd=build, check=True)
                subprocess.run([exe], cwd=build, check=True)
                print(f"{name}-pass source passed ASan and UBSan")


if __name__ == "__main__":
    main()
