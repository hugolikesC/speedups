"""Freeze the contest, register jobs, record calls, select finalists or check evidence."""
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
         not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == p.SEED,
         "use regular GIL CPython with GC and PYTHONHASHSEED=280173 and without -I or -E")
    data = dict(python=platform.python_version(), machine=platform.machine(),
                os=platform.system(), hash_seed=p.SEED)
    p.version(data)
    return data


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--register", choices=("dev", "confirm"))
    mode.add_argument("--measure", choices=("dev", "confirm"))
    mode.add_argument("--select", action="store_true")
    mode.add_argument("--verify", nargs="+", type=Path)
    mode.add_argument("--replay", nargs="+", type=Path)
    parser.add_argument("--entries", type=Path, default=p.HERE / "entries")
    parser.add_argument("--reject", action="append", default=[], metavar="CODE=REASON")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if not __debug__ or bool(args.measure) != bool(args.out):
        parser.error("enable assertions and use --out only and always with --measure")
    if args.reject and not args.freeze:
        parser.error("--reject belongs with --freeze")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("use an unused output filename in an existing directory")
    return args


def report(data):
    tried = sum(x == "ok" for x in data["probes"].values())
    print("Admitted", tried, "of", len(data["probes"]))
    for code, status in data["probes"].items():
        if status != "ok":
            print("Probe", code, status)
    for i, row in enumerate(data["results"]):
        for name, value in zip(row["order"], row["ns"]):
            if type(value) is str:
                print("Failure", i, row["job"]["app"], name, value)


def main(argv=None):
    args = arguments(argv)
    entries = args.entries.resolve()
    if args.freeze:
        rejected = {}
        for arg in args.reject:
            code, equal, reason = arg.partition("=")
            need(equal and code not in rejected, "expected unique CODE=REASON")
            rejected[code] = reason
        p.save(p.HERE / "sources.json", p.manifest(entries, rejected))
        return
    lock = p.locked(entries)
    if args.select:
        data = p.choose(p.development(), lock, p.panel_for(lock, None))
        p.save(p.HERE / "selection.json", data)
        print("Finalists", *data["picks"])
        return
    if args.register or args.measure:
        import execution
        stage = args.register or args.measure
        choice = p.selected(lock) if stage == "confirm" else None
        if args.register:
            path = p.HERE / (stage + "jobs.json")
            data = execution.panel(lock, choice)
            print(len(data["jobs"]), "jobs including",
                  sum(row["repeat"] is not None for row in data["jobs"]), "repeats")
        else:
            path = args.out
            panel = p.panel_for(lock, choice)
            data = execution.collect(lock, choice, panel, entries, runtime(), perf_counter_ns, True)
            report(data)
        need(p.locked(entries) == lock, "source drift during run")
        p.save(path, data)
        return
    for path in args.verify or args.replay:
        data = p.read(path)
        choice = p.selected(lock) if data["stage"] == "confirm" else None
        panel = p.panel_for(lock, choice)
        p.validate(data, lock, choice, panel)
        print("Verified", path.name, flush=True)
        if args.replay:
            import execution
            execution.replay(data, lock, choice, panel, entries, True)
            print("Replayed", path.name)
    need(p.locked(entries) == lock, "source drift during verification")


if __name__ == "__main__":
    main()
