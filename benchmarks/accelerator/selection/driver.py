"""Lock, train, measure, verify, assemble and replay recipe-level selection."""
import argparse
import gc
import os
from pathlib import Path
import platform
import sys
import sysconfig
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence as e
import experiment as x
import pinned as p
from pinned import need


def runtime():
    need(sys.implementation.name == "cpython" and sys.flags.no_site and gc.isenabled()
         and not sys.flags.ignore_environment and getattr(sys, "_is_gil_enabled", lambda: True)()
         and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"),
         "use regular GIL CPython 3.13 or 3.15 with PYTHONHASHSEED=280173 -B -S")
    result = dict(python=platform.python_version(), hash_seed=os.environ.get("PYTHONHASHSEED"),
                  machine=platform.machine(), os=platform.system())
    e.version(result)
    return result


def run(codes, examples, factory, tuner, measure):
    rows = {}
    for code in codes:
        row = x.attempt(code, examples[code], factory, tuner, training_only=not measure,
                        clock=perf_counter_ns if measure else None)
        rows[code] = row
        if row["status"] != "ok":
            print(code, row["stage"], row["reason"], file=sys.stderr, flush=True)
    print(sum(row["status"] == "ok" for row in rows.values()), "of", len(rows), "complete")
    return rows


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--check", nargs="?", const="all", choices=("all", *p.CODES), metavar="CODE")
    mode.add_argument("--measure", action="store_true")
    for action in ("verify", "replay", "join"):
        mode.add_argument("--"+action, type=Path, nargs="+", metavar="FILE")
    cli.add_argument("--out", type=Path, metavar="NEW")
    cli.add_argument("--source", type=Path, help="optional root of the pinned source export")
    cli.add_argument("--batch", type=int, choices=range(1, e.PARTS+1), metavar="I")
    args = cli.parse_args(argv)
    if not __debug__ or not sys.dont_write_bytecode:
        cli.error("use Python -B without -O")
    if args.measure != (args.batch is not None):
        cli.error("--measure requires --batch 1 through 9")
    if bool(args.measure or args.join) != bool(args.out) or (args.out and (
            args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir())):
        cli.error("--measure and --join require --out with an unused path")
    if args.source and (args.verify or args.join):
        cli.error("--source applies only to source-dependent actions")

    if args.freeze:
        package, examples = p.snapshot(args.source)
        p.save(p.HERE/"sources.json", e.manifest(p.hashes(package), p.hashes(examples)))
        return
    pin = e.locked()
    if args.join:
        p.save(args.out, e.join([p.read(path) for path in args.join], pin))
        return
    paths = args.verify or args.replay or []
    records = [p.read(path) for path in paths]
    for path, record in zip(paths, records):
        tag = e.validate(record, pin)
        print("Verified", path.name, tag, len(e.slots(record)), "slots")
    if args.verify:
        return
    env = runtime() if args.measure else None
    package, examples = p.snapshot(args.source)
    with p.runtime(package) as (factory, tuner):
        if args.replay:
            for path, data in zip(paths, records):
                for code, row in e.slots(data).items():
                    x.replay(code, row, examples[code], factory, tuner)
                print("Replayed", path.name)
        elif args.check:
            codes = p.CODES if args.check == "all" else (args.check,)
            rows = run(codes, examples, factory, tuner, False)
            if args.check != "all" and rows[args.check]["status"] != "ok":
                raise SystemExit(1)
        else:
            rows = run(e.codes(args.batch), examples, factory, tuner, True)
            result = e.record(pin, env, args.batch, rows)
            e.validate(result, pin)
    need(e.locked() == pin, "changed source lock")
    if args.measure:
        p.save(args.out, result)


if __name__ == "__main__":
    main()
