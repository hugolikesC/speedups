"""Record or verify the portable total-function study. See PLAN.md before use."""
import argparse
import gc
import os
from pathlib import Path
import platform
import sys
import sysconfig

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need


def runtime():
    flags = sys.flags
    need(sys.implementation.name == "cpython" and gc.isenabled() and flags.dont_write_bytecode
         and flags.no_site and flags.bytes_warning == 2 and not flags.optimize
         and not flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == p.HASH_SEED
         and all(sysconfig.get_config_var(k) in (None, 0, "0") for k in ("Py_DEBUG", "Py_GIL_DISABLED"))
         and getattr(sys, "_is_gil_enabled", lambda: True)(),
         "use regular CPython with PYTHONHASHSEED=952731 and -B -S -bb")
    env = dict(python=platform.python_version(), os=platform.system(),
               machine=platform.machine(), hash_seed=p.HASH_SEED)
    p.version(env)
    return env


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "probe", "select"):
        action.add_argument("--" + name, action="store_true")
    for name in ("register", "measure"):
        action.add_argument("--" + name, choices=("dev", "confirm"))
    for name in ("verify", "replay"):
        action.add_argument("--" + name, type=Path, nargs="+")
    parser.add_argument("--entries", type=Path, default=p.HERE / "entries")
    parser.add_argument("--stages", type=Path, default=p.POOL)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--reject", action="append", default=[], metavar="CODE=REASON")
    args = parser.parse_args(argv)
    if not __debug__ or bool(args.out) != bool(args.probe or args.measure):
        parser.error("enable assertions and supply --out exactly for --probe and --measure")
    if (args.reviews or args.reject) and not args.freeze:
        parser.error("only --freeze accepts --reviews or --reject")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("use a new file in an existing folder")
    return args


def freeze(args):
    reviews = args.reviews or p.HERE / "reviews"
    if reviews.is_file():
        reviews = p.read(reviews)["reviews"]
    rejected = {}
    for value in args.reject:
        code, sep, reason = value.partition("=")
        need(sep and code not in rejected, "expected one CODE=REASON per slot")
        rejected[code] = reason
    lock = p.manifest(args.entries, reviews, rejected)
    for code in p.CODES:
        if issue := p.excluded(lock, code):
            print(code, issue)
    p.save(p.HERE / "sources.json", lock)


def inspect(path, lock, entries, env):
    data = p.read(path)
    if env:
        need(env == data.get("runtime"), "replay requires matching interpreter and raw observations")
    if data["stage"] == "probes":
        p.validate_probes(data, lock)
        if env:
            import probes
            need(probes.collect(lock, entries, env, False) == data, "probe drift")
    else:
        checks = p.records("probes")
        choice = p.selected(lock, checks) if data["stage"] == "confirm" else None
        panel = p.registered(lock, checks, choice)
        if "ranking" in data:
            need(p.wire(data) == p.wire(p.selected(lock, checks)), "selection drift")
        elif "jobs" in data:
            need(p.wire(data) == p.wire(panel), "job registration drift")
        else:
            p.validate(data, lock, checks, choice, panel)
            if env:
                import execution as ex
                again = ex.collect(lock, entries, checks, choice, panel, env, progress=False)
                need(again == ex.outcomes(data), "replay result drift")
    print("Replayed" if env else "Verified", path.name, flush=True)


def record(args, lock):
    if args.probe:
        import probes
        data = probes.collect(lock, args.entries, runtime())
        print("Passed probes", sum(v == "ok" for v in data["slots"].values()), "of 99")
        return args.out, data
    checks = p.records("probes")
    print("Passed on both builds", len(p.eligible(lock, checks)), "of 99", flush=True)
    if args.select:
        data = p.choose(p.records("dev"), lock, checks, p.registered(lock, checks, None))
        print("Selected", *data["picks"])
        return p.HERE / "selection.json", data
    import execution as ex
    stage = args.register or args.measure
    choice = p.selected(lock, checks) if stage == "confirm" else None
    need(choice is None or choice["picks"], "no eligible finalists")
    if args.register:
        panel = ex.register(lock, checks, choice)
        print("Registered", len(panel["jobs"]), "jobs")
        return p.HERE / (stage + "jobs.json"), panel
    from time import perf_counter_ns
    panel = p.registered(lock, checks, choice)
    data = ex.collect(lock, args.entries, checks, choice, panel, runtime(), perf_counter_ns)
    return args.out, data


def main(argv=None):
    args = arguments(argv)
    p.POOL = args.stages
    if args.freeze:
        freeze(args)
        return
    lock = p.locked(args.entries)
    if args.verify or args.replay:
        env = runtime() if args.replay else None
        for path in args.verify or args.replay:
            inspect(path, lock, args.entries, env)
    else:
        path, data = record(args, lock)
        need(p.locked(args.entries) == lock, "source changed before saving")
        p.save(path, data)
        return
    need(p.locked(args.entries) == lock, "source changed during verification")


if __name__ == "__main__":
    main()
