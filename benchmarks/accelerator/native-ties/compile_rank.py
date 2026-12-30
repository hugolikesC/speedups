"""Build both test modules with the arm64 release settings in a new directory."""
import argparse
from hashlib import sha256
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
MODULES = {"Radix": "runs", "Chains": "buckets"}


def compile_one(which, data):
    stem = "rank" + which
    filename = "_" + stem + sysconfig.get_config_var("EXT_SUFFIX")
    includes = sorted({sysconfig.get_path(x) for x in ("include", "platinclude")})
    with TemporaryDirectory() as root:
        place = Path(root)
        env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": root,
               "TMPDIR": root, "LC_ALL": "C", "TZ": "UTC"}
        sdk = subprocess.check_output(["/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-path"],
                                      text=True, cwd=place, env=env).strip()
        (place / (stem + ".c")).write_bytes(data)
        args = ["/usr/bin/clang", "-isysroot", sdk, "-arch", "arm64", "-mmacosx-version-min=11.0",
                "-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-fvisibility=hidden", "-g0",
                "-Wall", "-Wextra", "-Werror", *("-I" + p for p in includes),
                "-bundle", "-undefined", "dynamic_lookup", "-Wl,-adhoc_codesign",
                stem + ".c", "-o", filename]
        subprocess.run(args, cwd=place, env=env, check=True)
        subprocess.run(["/usr/bin/codesign", "--verify", "--strict", filename],
                       cwd=place, env=env, check=True)
        return filename, (place / filename).read_bytes()


def build(root):
    if (not __debug__ or sys.platform != "darwin" or platform.machine() != "arm64"
            or sys.implementation.name != "cpython" or sys.abiflags
            or sysconfig.get_config_var("Py_GIL_DISABLED") or sysconfig.get_config_var("Py_DEBUG")
            or not (3, 10) <= sys.version_info[:2] <= (3, 15)):
        raise SystemExit("Use standard Apple Silicon CPython 3.10 through 3.15")
    root.mkdir(parents=True)
    for which in MODULES.values():
        data = (HERE / which / ("rank" + which + ".c")).read_bytes()
        filename, code = compile_one(which, data)
        assert (filename, code) == compile_one(which, data)
        assert b"/" + b"Users/" not in code and b"/private/" not in code
        path = root / filename
        with path.open("xb") as f:
            f.write(code)
        print(sha256(path.read_bytes()).hexdigest(), filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
