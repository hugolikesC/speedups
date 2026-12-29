"""Build the standalone _fastheadings wheel for this regular arm64 macOS CPython."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_wheel as checks
from check_wheel import require

SOURCE_SHA256 = "b7aa21b2b5f59cdb47899badfdc96f4d3c6584c82f3d185c80f91af5b805f05d"


def compile_extension(target, source):
    includes = sorted({sysconfig.get_path(k) for k in ("include", "platinclude")})
    require(all(Path(p).is_absolute() for p in includes) and
            any((Path(p) / "Python.h").is_file() for p in includes), "missing Python headers")
    with TemporaryDirectory() as folder:
        root = Path(folder)
        env = checks.environment(root)
        sdk = checks.tool(root, "/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-path")
        require(Path(sdk).is_absolute() and Path(sdk).is_dir(), "missing macOS SDK")
        flags = ["/usr/bin/clang", "-isysroot", sdk, "-arch", "arm64", "-mmacosx-version-min=11.0",
                 "-std=c11", "-O3", "-DNDEBUG", "-fPIC", "-fvisibility=hidden", "-g0",
                 "-Wall", "-Wextra", "-Werror", *("-I" + path for path in includes)]
        guard = f"""
#include <Python.h>
#if PY_MAJOR_VERSION != 3 || PY_MINOR_VERSION != {sys.version_info.minor}
#error "wrong CPython headers"
#endif
#if defined(Py_GIL_DISABLED) || defined(Py_DEBUG) || defined(Py_TRACE_REFS)
#error "unsupported CPython header configuration"
#endif
"""
        subprocess.run([*flags, "-fsyntax-only", "-x", "c", "-"], input=guard.encode("ascii"),
                       cwd=root, env=env, check=True)
        (root / "fastheadings.c").write_bytes(source)
        subprocess.run([*flags, "-bundle", "-undefined", "dynamic_lookup", "-Wl,-adhoc_codesign",
                        "fastheadings.c", "-o", target.module], cwd=root, env=env, check=True)
        return checks.read_file(root / target.module)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--module-dir", type=Path,
                        help="use this exact extension only if it matches both fresh builds")
    args = parser.parse_args()
    target = checks.host()
    path = args.outdir / target.wheel
    require(not path.exists() and not path.is_symlink(), "choose an unused output path")
    source = checks.read_file(HERE / "fastheadings.c")
    require(sha256(source).hexdigest() == SOURCE_SHA256, "wrong fastheadings.c")
    first = compile_extension(target, source)
    second = compile_extension(target, source)
    require(first == second, "independent builds differ")
    if args.module_dir is not None:
        require(not args.module_dir.is_symlink() and args.module_dir.is_dir(),
                "choose a trusted regular directory")
        supplied = checks.read_file(args.module_dir / target.module)
        require(supplied == first, "existing extension differs from the deployment-target build")
        first = supplied
    raw = checks.pack(target, first)
    checks.verify(target, raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(raw)
    require(checks.read_file(path) == raw, "wheel write failed")
    print(sha256(raw).hexdigest(), path.name)


if __name__ == "__main__":
    main()
