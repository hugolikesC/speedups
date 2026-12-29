"""Build an optional Speedups wheel for this macOS arm64 CPython interpreter.

Run from a trusted release checkout with matching headers and a portable wheel.
All compilation occurs in new temporary directories, never inside the package.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_native_wheel as checks
from check_native_wheel import require


def compile_extension(src, target):
    includes = sorted({sysconfig.get_path(key) for key in ("include", "platinclude")
                       if sysconfig.get_path(key)})
    require(includes and any((Path(path)/"Python.h").is_file() for path in includes),
            "missing matching development headers")
    with TemporaryDirectory(prefix="compile-") as temporary:
        root = Path(temporary)
        env = checks.environment(root)
        sdk = checks.tool(root, "/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-path")
        require(Path(sdk).is_absolute() and Path(sdk).is_dir(), "missing macOS SDK")
        base = ["/usr/bin/clang", "-isysroot", sdk, "-arch", "arm64", "-mmacosx-version-min=11.0",
                "-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-fvisibility=hidden", "-g0",
                "-Wall", "-Wextra", "-Werror", *("-I" + path for path in includes)]
        guard = f"""
#include <Python.h>
#if PY_MAJOR_VERSION != 3 || PY_MINOR_VERSION != {sys.version_info.minor}
#error "mismatched Python headers"
#endif
#if defined(Py_GIL_DISABLED) || defined(Py_DEBUG) || defined(Py_TRACE_REFS)
#error "unsupported CPython build flags"
#endif
"""
        subprocess.run([*base, "-fsyntax-only", "-x", "c", "-"], input=guard.encode("ascii"),
                       cwd=root, env=env, check=True)
        (root/"fused.c").write_bytes(src.files["speedups/fused.c"])
        # Use the linker's content-derived UUID and embedded ad-hoc signature. Resolve
        # CPython symbols from the importing process, never a build-host framework.
        subprocess.run([*base, "-bundle", "-undefined", "dynamic_lookup", "-Wl,-adhoc_codesign",
                        "fused.c", "-o", target.filename], cwd=root, env=env, check=True)
        return (root/target.filename).read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portable", type=Path)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--require-api", action="store_true", help="require all three public bundled APIs")
    args = parser.parse_args()
    src, target = checks.portable(args.portable), checks.host()
    path = args.outdir / src.wheel(target.tag)
    require(not path.exists() and not path.is_symlink(), "choose an unused output path")
    first = checks.pack(src, target, compile_extension(src, target))
    second = checks.pack(src, target, compile_extension(src, target))
    require(first == second, "independent builds differ")
    files = checks.verify(src, target, first)
    checks.exercise(src, target, files, first, require_api=args.require_api)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(first)
    require(path.read_bytes() == first, "wheel write failed")
    print(sha256(first).hexdigest(), path.name)


if __name__ == "__main__":
    main()
