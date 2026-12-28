"""Freeze, admit, measure and replay one composed online accelerator."""
import argparse
import gc
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle as o
import records as r
import study as s
from oracle import need


def runtime():
    need(sys.implementation.name == "cpython" and gc.isenabled() and
         getattr(sys, "_is_gil_enabled", lambda: True)() and not sys.flags.ignore_environment and
         os.environ.get("PYTHONHASHSEED") == s.HASH_SEED,
         "use regular GIL CPython with GC and PYTHONHASHSEED=280173 without -I or -E")
    env = dict(python=platform.python_version(), machine=platform.machine(),
               os=platform.system(), hash_seed=s.HASH_SEED)
    r.version(env)
    return env


def registration(frozen):
    entry = s.read(s.HERE/"eligibility.json")
    r.admitted(frozen, entry)
    return entry


def collect(base, frozen, checked, batch):
    env = runtime()
    codes = r.code_range(batch)
    accelerator = s.implementation()
    entries = {}
    for code in codes:
        prior = checked["entries"][code]
        entry = s.run(accelerator, base, code, frozen["apps"][code],
                      registered=prior, tick=perf_counter_ns)
        r.entry(code, entry, prior)
        entries[code] = entry
        print(s.description(code, entry), file=sys.stderr, flush=True)
    return r.record(checked, env, batch, entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--freeze", action="store_true")
    command.add_argument("--check", nargs="?", const="all", choices=("all", *o.CODES), metavar="CODE")
    command.add_argument("--measure", action="store_true")
    for mode in ("verify", "replay", "join"):
        command.add_argument("--"+mode, type=Path, nargs="+", metavar="FILE")
    parser.add_argument("--held-directory", type=Path, default=s.HERE)
    parser.add_argument("--out", type=Path, metavar="NEW")
    parser.add_argument("--batch", metavar="I/N")
    args = parser.parse_args()
    if not __debug__ or bool(args.measure or args.join) != bool(args.out):
        parser.error("enable assertions and pair --measure or --join with --out NEW")
    if args.batch and not args.measure:
        parser.error("use --batch I/N only with --measure")
    if args.out and (args.out.is_symlink() or args.out.exists() or not args.out.parent.is_dir()):
        parser.error("choose an unused output path")
    base = args.held_directory.resolve()
    if args.freeze:
        frozen = s.manifest(base)
        s.save(s.HERE/"sources.json", frozen)
        print(sum(bool(v) for v in frozen["apps"].values()), "of", len(o.CODES), "applications")
        return
    frozen = s.locked(base)
    if args.check:
        engine = s.implementation()
        if args.check != "all":
            code = args.check
            item = s.run(engine, base, code, frozen["apps"][code], visible=True)
            print(s.description(code, item))
            if item["status"] != "eligible":
                raise SystemExit(1)
            return
        checked = s.admit(engine, base, frozen)
        r.admitted(frozen, checked)
        need(s.wire(s.locked(base)) == s.wire(frozen), "source drift")
        path = s.HERE/"eligibility.json"
        if path.exists():
            need(s.wire(checked) == s.wire(registration(frozen)), "admission changed")
        else:
            s.save(path, checked)
        s.display(checked["entries"])
        if not any(x["status"] == "eligible" for x in checked["entries"].values()):
            raise SystemExit(1)
        return
    checked = registration(frozen)
    if args.measure:
        result = collect(base, frozen, checked, args.batch or "1/1")
    elif args.join:
        result = r.join([s.read(f) for f in args.join], checked)
    else:
        engine = s.implementation() if args.replay else None
        for path in args.verify or args.replay:
            data = s.read(path)
            r.validate(data, checked)
            if args.replay:
                r.replay(data, frozen, checked, base, engine)
            print(path.name, "replayed" if args.replay else "verified", s.fingerprint(data))
        result = None
    need(s.wire(s.locked(base)) == s.wire(frozen) and
         s.wire(checked) == s.wire(registration(frozen)), "changed study inputs")
    if result is not None:
        r.validate(result, checked)
        s.save(args.out, result)
        s.display(result["entries"])


if __name__ == "__main__":
    main()
