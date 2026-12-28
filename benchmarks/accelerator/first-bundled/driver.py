"""Register, measure or replay first batches on trusted local native wheels."""
import argparse
import gc
from importlib import import_module
from pathlib import Path
import os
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


def stage(root, wheel, tag, pin):
    identity = wheels.inspect_wheel(wheel, tag.replace(".", ""))
    need(identity["sources"] == pin["package"], "wheel differs from registered Python or C")
    directory = root / "speedups"
    directory.mkdir()
    # Write only registered paths and the checked platform extension.
    with ZipFile(wheel) as archive:
        for name in [*identity["sources"], identity["extension"]]:
            (root / name).write_bytes(archive.read(name))
    wheels.check_package(directory, pin["package"])
    extension = root / identity["extension"]
    need(p.digest(extension.read_bytes()) == identity["extension_sha256"] and
         p.digest(wheel.read_bytes()) == identity["sha256"], "wheel changed during staging")
    need(not any(key == "speedups" or key.startswith("speedups.") for key in sys.modules),
         "speedups was already present")
    sys.path.insert(0, str(root))
    try:
        package = import_module("speedups")
        core = import_module("speedups._fused")
    finally:
        sys.path.pop(0)
    need(Path(package.__file__) == directory / "__init__.py" and Path(core.__file__) == extension and
         type(core.map_once) is BuiltinFunctionType and core.map_once.__self__ is core,
         "unexpected package or native engine origin")
    detail = dict(filename=identity["filename"], sha256=identity["sha256"],
                  extension=identity["extension_sha256"], package=p.stamp(pin["package"]))
    return package, directory, detail


def runtime(measure):
    need(sys.implementation.name == "cpython" and
         sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1") and
         getattr(sys, "_is_gil_enabled", lambda: True)(), "use regular GIL CPython")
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
    action.add_argument("--freeze", action="store_true")
    action.add_argument("--measure", action="store_true")
    action.add_argument("--check", action="store_true")
    action.add_argument("--verify", type=Path, nargs="+")
    action.add_argument("--replay", type=Path)
    parser.add_argument("--package", type=Path, help="source speedups/ directory at the pinned revision")
    parser.add_argument("--only", choices=p.CODES, nargs="+", help="subset for an untimed check")
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if bool(args.measure or args.check or args.replay) != bool(args.wheel):
        parser.error("supply --wheel only and always with --measure, --check or --replay")
    if bool(args.measure) != bool(args.out):
        parser.error("--measure requires --out and only this action writes observations")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("supply an unused output filename")
    if args.package and not args.freeze:
        parser.error("--package belongs with --freeze")
    if args.only and (not args.check or len(set(args.only)) != len(args.only)):
        parser.error("use --only with --check and list each selected application once")
    return args


def main(argv=None):
    args = arguments(argv)
    if args.freeze:
        import study
        target = p.HERE / "sources.json"
        need(not target.exists() and not target.is_symlink(), "source lock already exists")
        directory = args.package or p.HERE.parents[2] / "speedups"
        package = wheels.package_hashes(directory)
        need(p.stamp(package) == p.PACKAGE, "supply the speedups/ sources from " + p.REVISION)
        suite = p.suite()
        entries = study.registration(suite)
        wheels.check_package(directory, package)
        pin = p.manifest(package, entries)
        need(pin["suite"] == suite, "suite changed during registration")
        p.write(target, pin)
        print("Registered", sum(v["status"] == "ok" for v in entries.values()), "of", len(entries))
        return
    pin = p.locked()
    if args.verify:
        records = [p.read(path) for path in args.verify]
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
        package, directory, artifact = stage(Path(temp).resolve(), args.wheel.resolve(), tag, pin)
        first = study.source(directory / "first.py", pin["package"]["speedups/first.py"])
        controls = study.source(p.SUITE / "methods.py", pin["suite"]["controls"])
        entries = study.run(pin, package, study.helpers(first, controls), tag, codes,
                            perf_counter_ns if args.measure else None)
    need(pin == p.locked(), "source drift during execution")
    if args.measure:
        record = dict(format=p.FORMAT, source=p.stamp(pin), runtime=host,
                      wheel=artifact, entries=entries)
        p.validate(record, pin)
        p.write(args.out, record)
    elif args.replay:
        study.replay(previous, entries)
        same = "recorded wheel" if artifact == previous["wheel"] else "different matching-source wheel"
        print("Replayed", args.replay.name, "without clocks using", same)
    else:
        need(all(e["status"] == "checked" and
                 all(row["ns"] == [1]*len(p.METHODS) for row in e["rows"])
                 for e in entries.values()), "some jobs failed")
        print("Checked", len(codes)*len(p.JOBS)*len(p.METHODS), "first calls without clocks")


if __name__ == "__main__":
    main()
