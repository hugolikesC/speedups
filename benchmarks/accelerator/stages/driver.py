"""Register, verify, measure or replay a paired panel of first two-stage jobs."""
import argparse
import gc
from importlib import import_module
import os
from pathlib import Path
import platform
import sys
import sysconfig
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from types import BuiltinFunctionType
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need
import wheels


def freeze(revision, directory, paths):
    import study
    target = p.HERE / "sources.json"
    need(not target.exists() and not target.is_symlink(), "source lock already exists")
    package = wheels.package_hashes(directory)
    artifacts = {}
    for tag, path in zip(p.BUILDS, paths, strict=True):
        identity = wheels.inspect_wheel(path, tag.replace(".", ""))
        need(identity.pop("sources") == package, "wheel differs from Python or C sources")
        artifacts[tag] = identity
    p.validate_sources(revision, package, artifacts)
    applications = p.suite()
    entries = study.registration(applications)
    wheels.check_package(directory, package)
    pin = p.manifest(revision, package, artifacts, entries)
    need(pin["applications"] == applications, "applications changed during registration")
    p.write(target, pin)
    print("Registered", sum(v["status"] == "ok" for v in entries.values()), "of", len(entries))


def stage(root, wheel, tag, pin):
    identity = wheels.inspect_wheel(wheel, tag.replace(".", ""))
    need(identity == dict(pin["wheels"][tag], sources=pin["package"]), "wrong registered wheel")
    directory = root / "speedups"
    directory.mkdir()
    with ZipFile(wheel) as archive:
        for name in [*identity["sources"], identity["extension"]]:
            (root / name).write_bytes(archive.read(name))
    wheels.check_package(directory, pin["package"])
    extension = root / identity["extension"]
    need(p.digest(extension.read_bytes()) == identity["extension_sha256"] and
         p.digest(wheel.read_bytes()) == identity["sha256"], "wheel changed during staging")
    need(not any(key == "speedups" or key.startswith("speedups.") for key in sys.modules),
         "speedups already imported")
    sys.path.insert(0, str(root))
    try:
        package = import_module("speedups")
        core = import_module("speedups._fused")
    finally:
        sys.path.pop(0)
    need(Path(package.__file__) == directory / "__init__.py" and Path(core.__file__) == extension
         and type(core.map_stages) is BuiltinFunctionType and core.map_stages.__self__ is core
         and "speedups.first" not in sys.modules, "unexpected package or native engine origin")
    return package, directory


def runtime(measure):
    need(sys.implementation.name == "cpython" and sys.version_info.releaselevel == "final"
         and not sys.abiflags and not any(sysconfig.get_config_var(k) in (1, "1")
                                         for k in ("Py_GIL_DISABLED", "Py_DEBUG"))
         and getattr(sys, "_is_gil_enabled", lambda: True)(), "use regular GIL CPython")
    if measure:
        need(gc.isenabled() and not sys.flags.ignore_environment and not sys.flags.optimize and
             sys.flags.no_site and os.environ.get("PYTHONHASHSEED") == p.HASH_SEED,
             "enable GC and use -B -S without -I or -E and with PYTHONHASHSEED=" + p.HASH_SEED)
    data = dict(python=platform.python_version(), os=platform.system(), machine=platform.machine(),
                hash_seed=p.HASH_SEED)
    p.version(data)
    return data


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--freeze", nargs=2, type=Path, metavar=("W313", "W315"))
    action.add_argument("--measure", action="store_true")
    action.add_argument("--check", action="store_true")
    action.add_argument("--verify", type=Path, nargs="+")
    action.add_argument("--replay", type=Path)
    parser.add_argument("--revision", metavar="SHA", help="pinned package commit")
    parser.add_argument("--package", type=Path, help="source speedups directory at that revision")
    parser.add_argument("--only", choices=p.CODES, nargs="+", help="subset for an untimed check")
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if not sys.dont_write_bytecode or not __debug__:
        parser.error("use -B without -O")
    if bool(args.measure or args.check or args.replay) != bool(args.wheel):
        parser.error("supply --wheel only and always with --measure, --check or --replay")
    if bool(args.measure) != bool(args.out):
        parser.error("--measure requires --out and only this action writes observations")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("supply an unused output filename")
    if bool(args.revision) != bool(args.freeze) or (args.package and not args.freeze):
        parser.error("use --freeze W313 W315 --revision SHA [--package DIR]")
    if args.only and (not args.check or len(set(args.only)) != len(args.only)):
        parser.error("use --only with --check and list each selected application once")
    return args


def main(argv=None):
    args = arguments(argv)
    if args.freeze:
        freeze(args.revision, args.package or p.HERE.parents[2] / "speedups", args.freeze)
        return
    pin = p.locked()
    if args.verify:
        records = [p.read(path) for path in args.verify]
        need(1 <= len(records) <= 2, "provide one or both records")
        for record in records:
            print("Verified", p.validate(record, pin), record["wheel"]["filename"])
        if len(records) == 2:
            kept, failures = p.pair(records, pin)
            print("Matched", len(kept), "applications and", len(failures), "exclusions")
        return

    import study
    host = runtime(args.measure)
    tag = p.version(host)
    codes = args.only or p.CODES
    if args.replay:
        previous = p.read(args.replay)
        need(p.validate(previous, pin) == tag, "replay on the recorded Python minor version")
    with TemporaryDirectory() as temp:
        package, directory = stage(Path(temp).resolve(), args.wheel.resolve(), tag, pin)
        first = study.source(directory / "first.py", pin["package"]["speedups/first.py"])
        controls = study.source(p.HERE / "controls.py", pin["files"]["controls.py"])
        entries = study.run(pin, package, study.helpers(first, controls), tag, codes,
                            perf_counter_ns if args.measure else None)
    need(pin == p.locked(), "source drift during execution")
    if args.measure:
        record = dict(format=p.FORMAT, source=p.stamp(pin), runtime=host,
                      wheel=pin["wheels"][tag], entries=entries)
        p.validate(record, pin)
        p.write(args.out, record)
    elif args.replay:
        study.replay(previous, entries)
        print("Replayed without clocks using the registered wheel")
    else:
        need(all(e["status"] == "checked" and
                 all(row["ns"] == [1]*len(p.METHODS) for row in e["rows"])
                 for e in entries.values()), "some jobs failed or were skipped")
        print("Checked", len(codes)*len(p.JOBS)*len(p.METHODS), "first calls without clocks")


if __name__ == "__main__":
    main()
