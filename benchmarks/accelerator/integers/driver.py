"""Lock, admit, measure, join and check whole-program integer comparisons."""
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
import trial as t
from trial import o, s, need


def runtime():
    need(sys.implementation.name == "cpython" and gc.isenabled() and sys.flags.no_site
         and not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == s.HASH_SEED
         and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1")
         and getattr(sys, "_is_gil_enabled", lambda: True)(),
         "use GIL CPython 3.13 or 3.15 with PYTHONHASHSEED=280173 -B -S")
    env = dict(python=platform.python_version(), machine=platform.machine(),
               os=platform.system(), hash_seed=s.HASH_SEED)
    e.version(env)
    return env


def run(codes, frozen, admitted, configs, clock=None):
    entries = {}
    for code in codes:
        prior = admitted["entries"][code]
        row = t.run(code, frozen, prior, configs, clock)
        e.entry(code, row, prior, timed=clock is not None)
        entries[code] = row
        print(s.description(code, row), file=sys.stderr, flush=True)
    return entries


def replay(data, frozen, admitted, configs):
    for code, expected in e.flatten(data).items():
        prior = admitted["entries"][code]
        if prior["status"] == "failed":
            actual = t.run(code, frozen)
        else:
            actual = t.run(code, frozen, prior, configs, full=expected["status"] == "failed")
        need(s.wire(e.logical(expected)) == s.wire(e.logical(actual)), "replay drift " + code)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = cli.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "admit", "measure"):
        group.add_argument("--"+name, action="store_true")
    group.add_argument("--check", nargs="?", const="all", choices=("all", *o.CODES), metavar="CODE")
    for name in ("join", "verify", "replay"):
        group.add_argument("--"+name, type=Path, nargs="+", metavar="FILE")
    cli.add_argument("--out", type=Path, metavar="NEW")
    cli.add_argument("--batch", type=int, choices=range(1, t.PARTS+1), metavar="I")
    args = cli.parse_args(argv)
    if not __debug__ or not sys.dont_write_bytecode:
        cli.error("use Python -B without -O")
    if bool(args.measure or args.join) != bool(args.out):
        cli.error("use --out NEW with --measure or --join")
    if args.measure != (args.batch is not None):
        cli.error("measurement requires --batch I where I is 1 through 9")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        cli.error("choose an unused path in an existing directory")
    if args.freeze:
        frozen = t.manifest()
        s.save(t.HERE/"sources.json", frozen)
        print(sum(bool(pin) for pin in frozen["apps"].values()), "of", len(o.CODES), "sources")
        return
    frozen = t.locked()
    if args.admit:
        admitted = e.admitted(frozen, t.admission(frozen))
        need(s.wire(frozen) == s.wire(t.locked()), "sources changed during admission")
        path = t.HERE/"eligibility.json"
        if path.exists():
            need(s.wire(admitted) == s.wire(e.registration(frozen)), "changed admission")
        else:
            s.save(path, admitted)
        s.display(admitted["entries"])
        return

    admitted = e.registration(frozen)
    output = None
    if args.check:
        codes = o.CODES if args.check == "all" else (args.check,)
        with t.engines() as (configs, _):
            checked = run(codes, frozen, admitted, configs)
        s.display(checked)
        if args.check != "all" and checked[args.check]["status"] != "ok":
            raise SystemExit(1)
    elif args.measure:
        env = runtime()
        with t.engines(perf_counter_ns) as (configs, setup):
            entries = run(e.codes(args.batch), frozen, admitted, configs, perf_counter_ns)
        output = e.record(admitted, env, args.batch, setup, entries)
    elif args.join:
        output = e.join([s.read(f) for f in args.join], admitted)
    else:
        files = args.verify or args.replay
        observed = [s.read(path) for path in files]
        for data in observed:
            e.validate(data, admitted)
        if args.replay:
            with t.engines() as (configs, _):
                for data in observed:
                    replay(data, frozen, admitted, configs)
        for file, data in zip(files, observed):
            print("Replayed" if args.replay else "Verified", file.name, s.fingerprint(data))
    need(s.wire(t.locked()) == s.wire(frozen) and
         s.wire(e.registration(frozen)) == s.wire(admitted), "changed study inputs")
    if output:
        e.validate(output, admitted)
        s.save(args.out, output)


if __name__ == "__main__":
    main()
