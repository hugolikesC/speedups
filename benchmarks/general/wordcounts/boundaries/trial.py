"""Paired complete WordRanking streams and independent exact-boundary batches."""
import argparse
from contextlib import contextmanager
from functools import partial
import gc
from hashlib import sha256
from importlib import util
from itertools import starmap
from pathlib import Path
import re
import sys
import sysconfig
from tempfile import TemporaryDirectory
from time import perf_counter_ns as tick

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT)]
import build
import fastdiff
import pairs
from seams import word_gaps

FROZEN = {
    "fastdiff.py": "98740996d8bb9be7d14cb5fa9b02b033b003500f3a0f9bb60a33431215269402",
    "fastdiff.c": "6691374fc19c7552f1e0b0e7c4cfd913005c84e595b248f6a238305fd76937f8",
    "seams.py": "bcbbc55411d5e57f5beba00930b2d7cae354627405f5d3ebcfa4dece94737751",
    "build.py": "9bfbacb421bf32157e9192f84181bfabd8764761c5ccda1e5a8b1bab44c5358d",
    "check.py": "e8308d070db808263f64733dc1ec1196132bb3c6ecd1185155f250f922d16336",
    "README.md": "713d84bcbdcf01177a351cd0ba639033dd566a74a9ae2f5d97b6e529eefd41c8",
    "ANALYSIS.md": "3412e090fa92936b1c75996e31b98db240b7306d4775ae186533e24b67faf0d8",
    "../trial.py": "01af2cf53f4ca4941d9bc35c103f6ce7e216aecddd642770ee53842b0c693689",
    "../sources.json": "137820c3812f0fccc4329a864e8b3d5529dd788a792b93392091bcd4bffbe5f5",
    "../../../../speedups/words.py": "1f2220fee3d76d96c95d2c9cc10246723b940ba1f89d70dff655f01f1e40e46d",
}
SELF = ("STUDY.md", "trial.py", "pairs.py", "tables.py", "test_trial.py",
        "../../../../speedups/__init__.py")
LOCK = HERE / "sources.json"
SCHEMA = "word-boundaries-v1"
FULL = ("Direct", "Builtin", "Package", "Split")
WORD = ("WordRanking", "PyPeel", "PyBounds", "CPeel", "CBounds")
CUTS = ("Scalar", "Power", "Python", "Native")


def filehash(path):
    return sha256(path.read_bytes()).hexdigest()


def module(path, name):
    spec = util.spec_from_file_location(name, path)
    mod = util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


for filename, checksum in FROZEN.items():
    if filehash(HERE / filename) != checksum:
        raise ValueError("frozen source changed " + filename)
# The parent driver adds its own tables.py search path at import time.
_paths = list(sys.path)
try:
    base = module(HERE.parent / "trial.py", "_boundaries_parent")
finally:
    sys.path[:] = _paths
from speedups import words

need, digest = base.need, base.digest


def manifest():
    need(Path(words.__file__).resolve() == ROOT / "speedups/words.py", "package origin")
    hashes = {name: filehash(HERE / name) for name in (*FROZEN, *SELF)}
    need(FROZEN.items() <= hashes.items(), "source drift")
    return dict(schema=SCHEMA, parent=base.lock(), files=hashes)


def lock():
    frozen = base.read(LOCK)
    need(frozen == manifest(), "source or fixture drift")
    return digest(frozen)


@contextmanager
def backend(active, supplied):
    if not active:
        yield None, None
        return
    with TemporaryDirectory() as tmp:
        path = supplied or build.build(Path(tmp))
        pin = filehash(path)
        module_ = fastdiff.load(path)
        yield module_, dict(kind="supplied" if supplied else "built", sha256=pin,
                            abi=sysconfig.get_config_var("SOABI"))
        need(filehash(path) == pin, "native extension changed")


def schedule(label, methods):
    n = len(methods)
    offsets = [(i + 1) // 2 if i % 2 else -i // 2 for i in range(n)]
    warm = sorted(methods, key=lambda name: digest([label, name]))
    rows = []
    for i in range(n):
        row = [methods[(i + j) % n] for j in offsets]
        rows.extend([row, row[::-1]])
    if len(rows) < 8:
        rows *= 2
    # Distinguish repeated rows of an even-order design when shuffling.
    scored = sorted(enumerate(rows), key=lambda item: digest([label, item]))
    return [warm] + [row for _, row in scored]


def history_methods(active):
    return FULL + (WORD if active else WORD[:-2])


def cut_methods(active):
    return CUTS if active else CUTS[:-1]


def engines(native):
    result = {"WordRanking": words}
    for backend_, tag in ((fastdiff, "Py"), (native, "C")):
        if backend_ is None:
            continue
        for variant in ("Peel", "Bounds"):
            name = tag + variant
            clone = module(ROOT / "speedups/words.py", "speedups._boundary_" + name)
            clone._gaps = partial(word_gaps, locate=getattr(backend_, variant.lower()), words=clone)
            result[name] = clone
    return result


def work(mod, docs):
    full = patched = identical = gaps = removed = added = padding = recounted = 0
    regions = []
    prev = None
    for raw in docs:
        if prev is None:
            plan = None
        elif raw == prev:
            plan = ()
        else:
            regions.append(mod._gaps(prev, raw))
            plan = mod._plan(prev, raw)
        if plan is None:
            full += 1
            recounted += len(raw)
        elif not plan:
            identical += 1
        else:
            patched += 1
            gaps += len(plan)
            removed += sum(b - a for a, b, p, q in plan)
            added += sum(q - p for a, b, p, q in plan)
            padding += 2 * (len(plan) - 1)
        prev = raw
    return dict(recounts=full, patched=patched, identical=identical, gaps=gaps,
                recounted=recounted, removed=removed, added=added, padding=padding,
                classified_bytes=recounted + removed + added + padding), regions


def reference():
    summary, docs, expected = base.reference()
    need(len(docs) == 58 and summary["ids"] == 176 and summary["k"] == 8, "history")
    return summary, docs, expected


def audit_history(summary, docs, expected, modules):
    names = tuple(sorted(set(base.h.NAME.findall(docs[0]))))
    vectors = base.h.reference(docs)["vocabulary/discovery"][1]["Scores"]
    inspected = {}
    for name, mod in modules.items():
        metrics, regions = work(mod, docs)
        if name == "WordRanking":
            need(metrics == summary["work"], "current package changed historical counts")
        elif name in ("PyPeel", "CPeel"):
            need((metrics, regions) == inspected["WordRanking"], "legacy cuts changed")
        elif name == "CBounds":
            need((metrics, regions) == inspected["PyBounds"], "native maximal cuts changed")
        inspected[name] = (metrics, regions)
        obj = mod.WordRanking.from_first(docs[0], base.h.K)
        need(obj.vocabulary == names, "first vocabulary")
        held = []
        for raw, scores in zip(docs, vectors, strict=True):
            held.append(obj.apply(raw))
            cache = obj._cache
            need(cache[0] == raw and tuple(cache[1]) == scores, "incorrect score vector")
        del obj
        base.exact(held, expected)
    return {name: dict(metrics, regions=digest(regions))
            for name, (metrics, regions) in inspected.items() if name in ("WordRanking", "PyBounds")}


def ranking_stream(cls, docs):
    it = iter(docs)
    raw = next(it)
    obj = cls.from_first(raw, base.h.K)
    yield obj.apply(raw)
    for raw in it:
        yield obj.apply(raw)


def run(name, modules, docs):
    if name in FULL:
        return base.run(name, docs)
    return ranking_stream(modules[name].WordRanking, docs)


def ranking_passes(order, modules, docs, expected, timed):
    scores = {name: [] for name in order[0]}
    for row in order if timed else order[:1]:
        for name in row:
            if timed:
                gc.collect(0)
                start = tick()
            stream = run(name, modules, docs)
            held = [next(stream)]
            if timed:
                first = tick()
            held.extend(stream)
            del stream
            if timed:
                end = tick()
                scores[name].append([end - start, first - start])
            base.exact(held, expected)
            del held
    return scores


def exact_cuts(got, expected):
    need(got == expected and type(got) is tuple
         and all(type(row) is tuple and all(type(i) is int for i in row) for row in got),
         "incorrect exact bounds")


def cut_passes(order, native, items, expected, timed):
    methods = dict(Scalar=pairs.scalar, Power=pairs.power, Python=fastdiff.bounds)
    if native:
        methods["Native"] = native.bounds
    scores = {name: [] for name in order[0]}
    for row in order if timed else order[:1]:
        for name in row:
            locate = methods[name]
            if timed:
                gc.collect(0)
                start = tick()
            held = tuple(starmap(locate, items))
            if timed:
                scores[name].append(tick() - start)
            exact_cuts(held, expected)
            del held
    return scores


def conduct(active, native=None, action="verify"):
    timed = action == "measure"
    need(action in ("measure", "verify", "replay"), "action")
    if action != "verify":
        need(active == (native is not None), "backend mismatch")
    summary, docs, expected = reference()
    modules = engines(native)
    hist = dict(snapshots=len(docs), bytes=sum(map(len, docs)), k=base.h.K,
                ids=summary["ids"], vocabulary=summary["vocabulary"],
                inputs=summary["inputs"], answers=summary["answers"],
                work=audit_history(summary, docs, expected, modules))
    jobs = {"history": dict(input=hist, order=schedule("history", history_methods(active)))}
    if action != "verify":
        scores = ranking_passes(jobs["history"]["order"], modules, docs, expected, timed)
        if timed:
            jobs["history"]["ns"] = scores
    for key, items, answers in pairs.cases():
        need(key not in jobs, "duplicate case")
        job = dict(input=pairs.metadata(items, answers), order=schedule(key, cut_methods(active)))
        if action != "verify":
            scores = cut_passes(job["order"], native, items, answers, timed)
            if timed:
                job["ns"] = scores
        jobs[key] = job
    return jobs


def validate(record, pin, jobs):
    need(record.keys() == {"schema", "manifest", "runtime", "build", "sequence", "jobs"}
         and record["schema"] == SCHEMA and record["manifest"] == pin
         and record["sequence"] == list(jobs) and record["jobs"].keys() == jobs.keys(),
         "record identity or coverage")
    env = base.runtime(record["runtime"])
    binary = record["build"]
    if binary is not None:
        abi_prefix = "cpython-" + "".join(env["python"].split(".")[:2])
        need(binary.keys() == {"abi", "kind", "sha256"} and binary["kind"] in ("built", "supplied")
             and re.fullmatch("[0-9a-f]{64}", binary["sha256"])
             and binary["abi"].startswith(abi_prefix), "native build ID")
    for name, expected in jobs.items():
        job = record["jobs"][name]
        methods = history_methods(binary is not None) if name == "history" else cut_methods(binary is not None)
        need(job.keys() == {"input", "order", "ns"}
             and base.wire(job["input"]) == base.wire(expected["input"])
             and job["order"] == expected["order"] == schedule(name, methods)
             and set(job["ns"]) == set(methods), name + " inputs or schedule")
        for scores in job["ns"].values():
            need(type(scores) is list and len(scores) == len(job["order"]), name + " pass count")
            if name == "history":
                need(all(type(x) is list and len(x) == 2 and type(x[0]) is type(x[1]) is int
                         and 0 < x[1] <= x[0] for x in scores), "whole-history clock pairs")
            else:
                need(all(type(x) is int and x > 0 for x in scores), name + " durations")
    return record


def verify(records, replay=False, supplied=None):
    pin = lock()
    jobs = {}
    for record in records:
        active = record["build"] is not None
        if active not in jobs:
            with backend(active and replay, supplied) as (native, _):
                jobs[active] = conduct(active, native, "replay" if replay else "verify")
        validate(record, pin, jobs[active])
    need(pin == lock(), "source changed during verification")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = cli.add_mutually_exclusive_group(required=True)
    for action in ("freeze", "check", "measure"):
        mode.add_argument("--" + action, action="store_true")
    for action in ("verify", "replay"):
        mode.add_argument("--" + action, nargs="+", type=Path)
    options = cli.add_mutually_exclusive_group()
    options.add_argument("--native", type=Path)
    options.add_argument("--python-only", action="store_true")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args(argv)
    if args.measure != bool(args.out) or not __debug__:
        cli.error("enable assertions and use --out only with --measure")
    if ((args.freeze or args.verify) and (args.native or args.python_only)) or (args.replay and args.python_only):
        cli.error("verification selects methods from records, native override applies to replay")
    if args.freeze:
        need(not LOCK.exists(), "source manifest already exists")
        pins = manifest()
        conduct(False)
        base.save(LOCK, pins)
        print("frozen", digest(pins))
        return
    if args.verify or args.replay:
        records = [base.read(path) for path in args.verify or args.replay]
        verify(records, bool(args.replay), args.native)
        for record in records:
            print("verified", digest(record))
        return
    pin = lock()
    active = not args.python_only
    if args.measure:
        need(not args.out.exists() and not args.out.is_symlink(), "choose a new output path")
        need(gc.isenabled(), "enable automatic collection")
        env = base.runtime(base.environment())
    with backend(active, args.native) as (native, binary):
        jobs = conduct(active, native, "measure" if args.measure else "replay")
    need(lock() == pin, "source changed")
    if args.measure:
        record = dict(schema=SCHEMA, manifest=pin, runtime=env, build=binary,
                      sequence=list(jobs), jobs=jobs)
        validate(record, pin, jobs)
        base.save(args.out, record)
        print("recorded", digest(record))
    else:
        print("verified", len(jobs), "jobs")


if __name__ == "__main__":
    main()
