"""Freeze, register, measure, verify or replay the first-map study."""
import argparse
import gc
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need


def runtime():
    need(sys.implementation.name == "cpython" and gc.isenabled() and
         getattr(sys, "_is_gil_enabled", lambda: True)() and not sys.flags.optimize and
         not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == p.HASH_SEED,
         "use regular GIL CPython with GC and PYTHONHASHSEED=280173 and without -I or -E")
    result = dict(python=platform.python_version(), machine=platform.machine(),
                  os=platform.system(), hash_seed=p.HASH_SEED)
    p.version(result)
    return result


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--freeze", action="store_true")
    group.add_argument("--register", action="store_true")
    group.add_argument("--measure", action="store_true")
    group.add_argument("--verify", nargs="+", type=Path)
    group.add_argument("--replay", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--entries", type=Path, default=p.HERE / "entries")
    parser.add_argument("--reject", action="append", default=[], metavar="CODE=REASON")
    args = parser.parse_args(argv)
    if not __debug__ or bool(args.measure) != bool(args.out):
        parser.error("enable assertions and pair --measure with --out NEW")
    if args.reject and not args.freeze:
        parser.error("--reject belongs with --freeze")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("use an unused output path")
    return args


def main(argv=None):
    args = arguments(argv)
    entries = args.entries.resolve()
    if args.freeze:
        rejected = {}
        for arg in args.reject:
            code, sep, reason = arg.partition("=")
            need(sep and code not in rejected, "supply unique CODE=REASON arguments")
            rejected[code] = reason
        p.save(p.HERE / "sources.json", p.manifest(entries, rejected))
        return
    lock = p.locked(entries)
    if args.register:
        import study
        data = study.admit(lock, entries)
        need(lock == p.locked(entries), "source drift during registration")
        p.save(p.HERE / "admission.json", data)
        print("Registered", sum(row["status"] == "ok" for row in data["entries"].values()), "of 99")
        return
    data = p.admitted(lock)
    if args.measure:
        import study
        result = study.collect(lock, entries, data, runtime(), perf_counter_ns)
        need(lock == p.locked(entries), "source drift during measurement")
        p.save(args.out, result)
        return
    for path in args.verify or args.replay:
        record = p.read(path)
        p.validate(record, data)
        print("Verified", path.name, flush=True)
        if args.replay:
            import study
            study.replay(record, lock, entries, data)
            print("Replayed", path.name)
    need(lock == p.locked(entries), "source drift during validation")


if __name__ == "__main__":
    main()
