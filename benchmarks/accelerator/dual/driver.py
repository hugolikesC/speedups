"""Freeze, probe, register, measure, select, verify or replay dual evidence."""
import argparse
import gc
import os
from pathlib import Path
import platform
import sys
import sysconfig
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need


def runtime():
    need(sys.implementation.name == "cpython" and gc.isenabled() and not sys.flags.optimize and
         all(sysconfig.get_config_var(k) in (None, 0, "0") for k in ("Py_DEBUG", "Py_GIL_DISABLED"))
         and getattr(sys, "_is_gil_enabled", lambda: True)() and not sys.flags.ignore_environment
         and os.environ.get("PYTHONHASHSEED") == p.HASH_SEED,
         "use regular GIL CPython with GC, PYTHONHASHSEED=804731 and without -I or -E")
    data = dict(python=platform.python_version(), os=platform.system(), machine=platform.machine(),
                hash_seed=p.HASH_SEED)
    p.version(data)
    return data


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--probe", action="store_true")
    mode.add_argument("--register", choices=("dev", "confirm"))
    mode.add_argument("--measure", choices=("dev", "confirm"))
    mode.add_argument("--select", action="store_true")
    mode.add_argument("--verify", nargs="+", type=Path)
    mode.add_argument("--replay", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--entries", type=Path, default=p.HERE / "entries")
    parser.add_argument("--reject", action="append", default=[], metavar="CODE=REASON")
    args = parser.parse_args(argv)
    if not __debug__ or bool(args.out) != bool(args.probe or args.measure):
        parser.error("enable assertions and supply --out only and always with --probe or --measure")
    if args.reject and not args.freeze:
        parser.error("use --reject with --freeze")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("use an unused output path in an existing directory")
    return args


def inspect(path, lock, entries, replay):
    data = p.read(path)
    if data["stage"] == "probes":
        p.validate_probes(data, lock)
        if replay:
            import admission
            need(admission.collect(lock, entries, data["runtime"], False) == data, "probe drift")
    else:
        checked = p.records("probes")
        choice = p.selected(lock, checked) if data["stage"] == "confirm" else None
        panel = p.registered(lock, checked, choice)
        p.validate(data, lock, checked, choice, panel)
        if replay:
            import execution
            execution.replay(data, lock, entries, checked, choice, panel)
    print("Replayed" if replay else "Verified", path.name, flush=True)


def main(argv=None):
    args = arguments(argv)
    entries = args.entries.resolve()
    if args.freeze:
        rejected = {}
        for value in args.reject:
            code, sep, reason = value.partition("=")
            need(sep and code not in rejected, "expected unique CODE=REASON")
            rejected[code] = reason
        p.save(p.HERE / "sources.json", p.manifest(entries, rejected))
        return
    lock = p.locked(entries)
    if args.verify or args.replay:
        for path in args.verify or args.replay:
            inspect(path, lock, entries, bool(args.replay))
        need(p.locked(entries) == lock, "source drift during verification")
        return
    if args.probe:
        import admission
        path = args.out
        data = admission.collect(lock, entries, runtime())
        print("Passed probes", sum(v == "ok" for v in data["slots"].values()), "of 99")
    else:
        checked = p.records("probes")
        print("Qualified on both builds", len(p.qualified(checked, lock)), "of 99")
        if args.select:
            path = p.HERE / "selection.json"
            data = p.choose(p.records("dev"), lock, checked, p.registered(lock, checked, None))
            print("Finalists", *data["picks"])
        else:
            import execution
            stage = args.register or args.measure
            choice = p.selected(lock, checked) if stage == "confirm" else None
            if args.register:
                path = p.HERE / (stage + "jobs.json")
                need(choice is None or choice["picks"], "no finalists")
                data = execution.register(lock, checked, choice)
                print("Registered", len(data["jobs"]), "jobs")
            else:
                path = args.out
                panel = p.registered(lock, checked, choice)
                data = execution.collect(lock, entries, checked, choice, panel, runtime(), perf_counter_ns)
    need(p.locked(entries) == lock, "source drift")
    p.save(path, data)


if __name__ == "__main__":
    main()
