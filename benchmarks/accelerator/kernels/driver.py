"""Freeze, admit, screen and confirm stream-loop kernels."""
import argparse
import gc
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from audit import require


def runtime():
    require(sys.implementation.name == "cpython" and sys.version_info[:2] in ((3, 13), (3, 15))
            and getattr(sys, "_is_gil_enabled", lambda: True)()
            and platform.system() == "Darwin" and platform.machine() == "arm64"
            and gc.isenabled() and not sys.flags.optimize and not sys.flags.ignore_environment
            and os.environ.get("PYTHONHASHSEED") == p.SEED, "use recorded runtime conditions")
    return dict(python=".".join(map(str, sys.version_info[:3])), os=platform.system(),
                machine=platform.machine(), hash_seed=p.SEED)


def progress(code, result):
    detail = " ".join(result.get(k, "") for k in ("where", "reason")).strip()
    print(code, result["status"], detail, file=sys.stderr, flush=True)


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--freeze", action="store_true")
    group.add_argument("--check", action="store_true", help="register correctness before the screen")
    group.add_argument("--measure", choices=("dev", "confirm"))
    group.add_argument("--join", nargs="+", type=Path, help="development batches")
    group.add_argument("--select", action="store_true")
    group.add_argument("--verify", nargs="+", type=Path)
    group.add_argument("--replay", nargs="+", type=Path)
    parser.add_argument("--entries", type=Path, default=p.HERE/"entries")
    parser.add_argument("--reject", action="append", default=[], metavar="CODE=REASON")
    parser.add_argument("--batch", default="1/1")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if bool(args.out) != bool(args.measure or args.join):
        parser.error("supply --out only and always with --measure or --join")
    if args.reject and not args.freeze:
        parser.error("--reject belongs with --freeze")
    if args.batch != "1/1" and args.measure != "dev":
        parser.error("--batch belongs with --measure dev")
    return args


def main(argv=None):
    args = arguments(argv)
    base = args.entries
    if args.freeze:
        rejected = {}
        for exclusion in args.reject:
            code, _, reason = exclusion.partition("=")
            require(code not in rejected, "duplicate exclusion")
            rejected[code] = reason
        lock = p.manifest(base, rejected)
        p.commit(p.HERE/"sources.json", lock)
        print(sum(bool(v) for v in lock["entries"].values()), "present of", len(p.CODES))
        return
    lock = p.locked(base)
    if args.check:
        require(sys.version_info[:2] == (3, 13) or (p.HERE/"admission.json").exists(),
                "create admission on 3.13")
        results = p.preflight(lock, base)
        for code, result in results["entries"].items():
            progress(code, result)
        require(p.locked(base) == lock, "source changed during admission")
        p.commit(p.HERE/"admission.json", results)
        print(sum(v["status"] == "eligible" for v in results["entries"].values()), "eligible")
        return
    admission = p.registered(lock)
    selected = p.HERE/"selection.json"
    if args.measure or args.join:
        require(not args.out.exists(), "choose a new output")
        if args.measure != "confirm":
            require(not selected.exists(), "development locked")
        choice = p.decision(lock, admission)[1] if args.measure == "confirm" else None
        if args.measure:
            record = p.measure(lock, admission, choice, base, args.batch, runtime(),
                               perf_counter_ns, progress)
        else:
            record = p.join([p.read(path) for path in args.join], lock, admission)
        p.validate(record, lock, admission, choice)
        require(p.locked(base) == lock and p.registered(lock) == admission, "locks changed")
        if choice:
            require(p.decision(lock, admission)[1] == choice, "selection changed")
        p.save(args.out, record)
    elif args.select:
        _, choice = p.decision(lock, admission, create=True)
        print("Finalists", *choice["codes"])
        print("Seeds", *choice["seeds"])
    else:
        dev, choice = p.decision(lock, admission) if selected.exists() else (None, None)
        for path in args.verify or args.replay:
            record = p.read(path)
            selection = choice if record["phase"] == "confirm" else None
            tag = p.validate(record, lock, admission, selection)
            if dev and not selection:
                official = dev[p.BUILDS.index(tag)]
                digest = p.mark(official) if record["batch"] == "1/1" else (
                    official["parts"].get(record["batch"]))
                require(p.mark(record) == digest, "not in locked development")
            if args.replay:
                p.replay(record, lock, admission, selection, base)
            print(path.name, tag, record["phase"], "replayed" if args.replay else "verified")
        require(p.locked(base) == lock, "source changed")


if __name__ == "__main__":
    main()
