"""Offline checks for the pinned loader, including rejection before decompression or staging."""
import _imp
import argparse
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import posix
import stat
import sys
import sysconfig
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lean_native_from_wheel as loader
import native_manifest
sys.path.pop(0)


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def reject(call):
    try:
        call()
    except (OSError, loader.Refused, zlib.error):
        return
    raise AssertionError("unsafe case accepted")


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected work")


def reject_inputs(native, other, portable, tmp):
    def failed(path):
        reject(lambda: loader.run_with_wheel(path, forbidden))

    # No ZIP member inflation before the complete authenticated snapshot is available.
    with patch.object(zlib, "decompressobj", forbidden):
        failed(other)
        failed(portable)
        failed(tmp / "unknown.whl")
        with patch.dict(sys.modules, {"speedups.first": None}):
            failed(native)
        for name, value in (("platform", "linux"), ("abiflags", "t"), ("abiflags", "d"),
                            ("gettotalrefcount", lambda: 10), ("_is_gil_enabled", lambda: False),
                            ("dont_write_bytecode", False)):
            with patch.object(sys, name, value, create=True):
                failed(native)
        with patch.object(_imp, "extension_suffixes", return_value=[".abi3.so"]):
            failed(native)
        for cpu, version in (("x86_64", "24.0"), ("arm64", "19.0")):
            with patch.object(posix, "uname", return_value=SimpleNamespace(machine=cpu, release=version)):
                failed(native)
        target = tmp / native.name
        data = native.read_bytes()
        for body in (data[:11], data + b"!", data[:-1]+bytes([data[-1]^1]),
                     other.read_bytes(), b"0"*200_001):
            target.write_bytes(body)
            failed(target)
        target.unlink()
        target.symlink_to(native)
        failed(target)
        target.unlink()
        os.mkfifo(target)
        failed(target)
        target.unlink()
    # A wrong decoded hash or member boundary must fail before any source execution.
    pin, length, members = loader.RELEASE[native.name]
    with patch.object(loader, "private_folder", forbidden):
        for i, (offset, size, decoded, digest) in enumerate(members):
            for wrong in ((offset, size, decoded, "0"*64),
                          (offset, size+1, decoded, digest),
                          (offset, size-1, decoded, digest),
                          (offset, size, decoded-1, digest)):
                changed = (*members[:i], wrong, *members[i+1:])
                with patch.dict(loader.RELEASE, {native.name: (pin, length, changed)}):
                    failed(native)
    with patch.dict(os.environ, {"TMPDIR": "relative"}):
        failed(native)
    unsafe = tmp / "untrusted"
    unsafe.mkdir()
    unsafe.chmod(0o777)
    with patch.dict(os.environ, {"TMPDIR": str(unsafe)}):
        failed(native)
    need(not list(unsafe.iterdir()), "wrote into unsafe parent")
    unsafe.rmdir()


def exercise(native, temp, fail):
    calls = []
    jobs = ("stages", "map")
    old_path = list(sys.path)

    def callback(api):
        calls.append(api.__name__)
        folder = Path(api.__file__).parent
        core = sys.modules["speedups._fused"]
        so = Path(core.__file__)
        need(folder.parent == temp and list(folder.iterdir()) == [so], "unexpected staged paths")
        need(stat.S_IMODE(folder.stat().st_mode) == 0o700 and
             stat.S_IMODE(so.stat().st_mode) == 0o600, "private modes")
        need(sha256(so.read_bytes()).hexdigest() == loader.RELEASE[native.name][2][2][3],
             "extension bytes changed")
        need(core.map_once.__self__ is core and core.map_stages.__self__ is core,
             "unexpected native origin")
        need(not Path(api.__file__).exists() and not Path(sys.modules["speedups"].__file__).exists(),
             "Python source should have remained in memory")
        if fail:
            (folder / "leftover").write_bytes(b"extra")
            raise LookupError("synthetic callback error")
        return loader.examples(jobs, "bundled", api)

    with patch.dict(os.environ, {"TMPDIR": str(temp)}):
        try:
            actual = loader.run_with_wheel(native, callback)
        except LookupError as error:
            need(fail and str(error) == "synthetic callback error", "callback exception changed")
        else:
            need(not fail and loader.examples(jobs, "direct") == actual == loader.examples(jobs, "keys"),
                 "reply mismatch")
    need(calls == ["speedups.first"] and not list(temp.iterdir()), "callback count or cleanup")
    need(sys.path == old_path and not any(n == "speedups" or n.startswith("speedups.")
                                          for n in sys.modules), "module cleanup")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("release", type=Path)
    cli.add_argument("--original", type=Path, default=HERE.parent / "native_from_wheel.py")
    cli.add_argument("--callback-failure", action="store_true")
    args = cli.parse_args()
    tag = loader.runtime()
    from _frozen_importlib import module_from_spec
    from _frozen_importlib_external import spec_from_file_location
    need(module_from_spec is importlib.util.module_from_spec and
         spec_from_file_location is importlib.util.spec_from_file_location, "bootstrap API drift")
    need(sysconfig.get_config_var("EXT_SUFFIX") == _imp.extension_suffixes()[0] and
         not any(sysconfig.get_config_var(k) in (1, "1") for k in ("Py_DEBUG", "Py_GIL_DISABLED")),
         "ABI differs from configured Python")
    text = Path(loader.__file__).read_text(encoding="utf8")
    generated = native_manifest.generate(args.release, args.original)
    need(text.count(generated) == 1, "manifest differs")
    paths = [args.release.resolve() / name for name in loader.RELEASE]
    matching = next(f for f in paths if f"-cp{tag}-" in f.name)
    other = next(f for f in paths if f != matching and "-cp" in f.name)
    portable = next(f for f in paths if "-py3-" in f.name)
    with TemporaryDirectory() as folder:
        temp = Path(folder).resolve()
        reject_inputs(matching, other, portable, temp)
        exercise(matching, temp, args.callback_failure)
    print("CPython", sys.version.split()[0], "verified manifest and rejection checks plus",
          "exception cleanup" if args.callback_failure else "both bundled APIs and cleanup")


if __name__ == "__main__":
    main()
