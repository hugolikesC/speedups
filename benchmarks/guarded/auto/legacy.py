"""Optional secondary study over the frozen parent applications. Start with raw regexes."""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t
import tables
from patterns import reference

LOCK = HERE / "legacy-sources.json"
a, b, need = t.a, t.b, t.need


def previous():
    spec = spec_from_file_location("_previous_guard_study", HERE.parent/"trial.py")
    parent = module_from_spec(spec)
    sys.modules[spec.name] = parent
    spec.loader.exec_module(parent)
    return parent


def manifest(parent, anchor):
    return dict(format="regex-auto-legacy-1", sources=t.sources(), bridge=t.pin(HERE/"legacy.py"),
                original=b.digest(anchor), seeds=parent.seeds(anchor), apps=anchor["applications"])


def run(parent, lock, codes, tick=None):
    def load(code):
        pin = lock["apps"][code]
        if pin is None:
            return {"missing": True}
        path = parent.application_path(parent.APPS, code)
        result = parent.jobs.load_app(code, path, pin, lock["seeds"])
        if type(result) is dict:
            return result
        label, cases = result
        jobs = {}
        for key, prior in cases.items():
            ordinary = reference(*prior.spec)
            job = a.oracle(ordinary.pattern, 0, prior.docs, ordinary)
            need(job.expected == prior.expected, "legacy reference changed")
            job.meta.update(shape="Legacy", starts=prior.info["positions"])
            jobs[key] = job
        return label, jobs
    return t.evaluate(load, codes, b.STAGES[1:], tick)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    opts = cli.add_mutually_exclusive_group(required=True)
    opts.add_argument("--freeze", action="store_true")
    opts.add_argument("--check", nargs="?", const="all", choices=("all", *a.CODES), metavar="CODE")
    opts.add_argument("--measure", action="store_true")
    opts.add_argument("--report", type=Path, nargs=2, metavar="FILE")
    for name in ("verify", "replay"):
        opts.add_argument("--"+name, type=Path, nargs="+")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args(argv)
    if args.measure != bool(args.out):
        cli.error("only --measure requires --out")
    codes = [args.check] if args.check and args.check != "all" else a.CODES
    parent = previous()
    anchor = parent.lockfile()
    parent.check_paths(anchor, codes)
    lock = manifest(parent, anchor)
    if args.freeze:
        b.save(LOCK, lock)
        return
    need(b.read(LOCK) == lock, "legacy freeze changed")
    if args.check:
        rows = run(parent, lock, codes)
        print("Checked legacy", sum("jobs" in v for v in rows.values()), "of", len(codes), b.digest(rows))
    elif args.measure:
        need(not args.out.exists(), "choose a new output path")
        body = dict(manifest=b.digest(lock), seeds=lock["seeds"], runtime=b.runtime(),
                    rows=run(parent, lock, codes, tick=perf_counter_ns))
        parent.check_paths(anchor, codes)
        need(manifest(parent, parent.lockfile()) == lock, "legacy sources changed")
        t.verify(body, lock, legacy=True)
        b.save(args.out, body)
    elif args.report:
        sys.stdout.write(tables.render(args.report, lock, legacy=True))
    else:
        rerun = run(parent, lock, codes) if args.replay else None
        for file in args.verify or args.replay:
            body = b.read(file)
            reference_rows = t.verify(body, lock, legacy=True)
            if rerun is not None:
                need(b.wire(reference_rows) == b.wire(rerun), "legacy replay drift")
            print("Verified legacy", file.name, b.digest(body))


if __name__ == "__main__":
    main()
