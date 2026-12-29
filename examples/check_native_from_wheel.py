"""Offline checks with the complete 0.21.0 release directory. Run with -I -B -S."""
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

spec = spec_from_file_location("native_from_wheel", Path(__file__).with_name("native_from_wheel.py"))
example = module_from_spec(spec)
spec.loader.exec_module(example)


def need(condition, reason):
    if not condition:
        raise AssertionError(reason)


def rejected(path):
    def unexpected(*_):
        raise AssertionError("untrusted archive reached ZIP parsing or application code")

    with patch("zipfile.ZipFile", unexpected):
        try:
            example.run_with_wheel(path, unexpected)
        except (example.Refused, OSError):
            return
    raise AssertionError("unsafe candidate accepted")


def refusals(native, other, portable):
    rejected(other)
    rejected(portable)
    rejected("unknown.whl")
    with patch.dict(sys.modules, {"speedups": None}):
        rejected(native)
    with patch.object(sys, "platform", "linux"):
        rejected(native)
    with patch.object(sys, "abiflags", "t"):
        rejected(native)
    with patch.object(sys, "dont_write_bytecode", False):
        rejected(native)
    for machine, release in (("x86_64", "24.0"), ("arm64", "19.0")):
        with patch.object(example.os, "uname", return_value=SimpleNamespace(machine=machine, release=release)):
            rejected(native)
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / native.name
        body = native.read_bytes()
        for changed in (body[:11], body + b"extra", body[:9]+bytes([body[9]^1])+body[10:],
                        other.read_bytes(), b"0"*200_001):
            target.write_bytes(changed)
            rejected(target)
        target.unlink()
        target.symlink_to(native)
        rejected(target)


def execute(native, fail):
    def no_external_work(event, args):
        if event.startswith(("subprocess.", "socket.", "os.system", "os.exec", "os.spawn")):
            raise AssertionError("external work attempted")

    sys.addaudithook(no_external_work)
    calls = []
    jobs = ("stages", "map")

    def run(api):
        folder = Path(api.__file__).parent
        calls.append(folder)
        core = sys.modules["speedups._fused"]
        expected = {"__init__.py", "first.py", Path(core.__file__).name}
        need({p.name for p in folder.iterdir()} == expected, "unexpected staged files")
        need(Path(core.__file__).parent == folder and core.map_once.__self__ is core
             and core.map_stages.__self__ is core, "wrong native origin")
        if fail:
            raise LookupError("synthetic callback error")
        return example.examples(jobs, "bundled", api)

    old_path = list(sys.path)
    try:
        values = example.run_with_wheel(native, run)
    except LookupError as error:
        need(fail and str(error) == "synthetic callback error", "lost callback error")
    else:
        need(not fail and values == example.examples(jobs, "direct")
             == example.examples(jobs, "keys"), "incomplete or wrong reply")
    need(len(calls) == 1 and not calls[0].exists(), "callback count or temporary directory")
    need(sys.path == old_path and not any(n == "speedups" or n.startswith("speedups.")
                                          for n in sys.modules), "module cleanup")


def main(args):
    if len(args) not in (1, 2) or len(args) == 2 and args[1] != "--callback-failure":
        raise SystemExit("Supply RELEASE_DIRECTORY [--callback-failure]")
    tag = example.runtime()
    root = Path(args[0]).resolve()
    paths = [root / name for name in example.SHA256]
    need(len(paths) == 7, "allowlist length")
    for path in paths:
        need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 200_000,
             "missing release file")
        need(hashlib.sha256(path.read_bytes()).hexdigest() == example.SHA256[path.name],
             "release hash")
    native = next(p for p in paths if f"-cp{tag}-" in p.name)
    other = next(p for p in paths if p != native and "-cp" in p.name)
    portable = next(p for p in paths if "-py3-" in p.name)
    refusals(native, other, portable)
    execute(native, len(args) == 2)
    print("CPython", sys.version.split()[0], "verified pins, refusals and",
          "callback failure cleanup" if len(args) == 2 else "both APIs and cleanup")


if __name__ == "__main__":
    main(sys.argv[1:])
