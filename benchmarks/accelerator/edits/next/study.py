"""Paired comparison of two checked ordered reducers with the original and four controls."""
from __future__ import annotations

import argparse
import gc
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as tick

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import trial as prior
from trial import digest, need, wire
from candidate.speedups import _edited, _native_build, accelerator, fastedits

SCHEMA = "ordered-edits-next-v1"
SEEDS = (2037883, 3961121)
LOCK = HERE / "sources.json"
GROUPS = {k: v + ("Python" + v[-1], "Native" + v[-1]) for k, v in prior.GROUPS.items()}
METHODS = GROUPS["snapshots"] + GROUPS["splices"]
PINS = {
    "../sources.json": "c2ffe19c37edb7ad0f9b582af57394f737211eeaf5da34e494723f04131896ca",
    "candidate/speedups/_edited.py": "1a1b61085040344ba996213366caf5a13cfc8c6811afc5783160958468863787",
    "candidate/speedups/editops.c": "cee3299ce4a788ff53c1d38534235380bb35b9b261cf42a719fad04af2f626c0",
    "candidate/speedups/fastedits.py": "ff83e472f31b066b45e9cf65d03a4a61ce906ad7f012ce9d327dec8504312a94",
    "candidate/speedups/_native_build.py": "6ae116036d3d7b381fbabd586a96bbef4606494f5d28bb00e045d415607f4b67",
}
FILES = (*PINS, "study.py", "tables.py", "test_study.py", "README.md", "PLAN.md",
         "candidate/README.md", "candidate/check.py", "candidate/speedups/accelerator.py",
         "candidate/speedups/__init__.py")


def sources():
    old = prior.lock()
    need(prior.HERE == HERE.parent and not set(SEEDS).intersection(prior.scenarios.SEEDS),
         "parent location or seed overlap")
    for module in (_edited, _native_build, fastedits, accelerator):
        path = HERE / "candidate/speedups" / (module.__name__.rsplit(".", 1)[1] + ".py")
        need(Path(module.__file__).resolve() == path, "candidate import location")
    files = {f: sha256((HERE / f).read_bytes()).hexdigest() for f in FILES}
    need(all(files[k] == v for k, v in PINS.items()), "candidate or parent drift")
    for name in ("__init__.py", "accelerator.py"):
        need(files["candidate/speedups/" + name] == old["files"]["frozen/speedups/" + name],
             "different support code")
    return files


def cases():
    pairs = [(label, seed) for label in prior.scenarios.TASKS for seed in SEEDS]
    return {f"{label}/{seed}": (label, seed) for label, seed in sorted(pairs, key=digest)}


def schedule(key):
    names = sorted(METHODS, key=lambda name: digest([key, name]))
    offsets = (0, 1, -1, 2, -2, 3, -3, 4, -4, 5)
    rows = [[names[(i + j) % 10] for j in offsets] for i in range(10)]
    warm = sorted(names, key=lambda name: digest(["warm", key, name]))
    return [warm] + sorted(rows, key=lambda row: digest([key, row]))


def drivers(ops):
    """Choose the dispatcher before the clock. Keep the original six generators."""
    class Loaded(accelerator.Accelerator):
        __slots__ = ()

        def edits(self, project, merge, identity):
            return _edited.Edited(project, merge, identity, strategy=self.strategy,
                                  capacity=self.capacity, verify=self.verify, native=ops)

    def candidate(factory, snapshots):
        def run(name, method, payload, meter=None, observe=False):
            task = prior.scenarios.TASKS[name]
            project, merge = task.project, task.merge
            if observe:
                meter.update(projected=0, merges=0)
                project = prior.instrument(project, meter, "projected")
                merge = prior.instrument(merge, meter, "merges")
            engine = factory().edits(project, merge, task.identity)
            if snapshots:
                for rows in payload:
                    yield engine.apply(rows)
            else:
                initial, frames = payload
                yield engine.apply(initial)
                for frame in frames:
                    yield engine.edit(*frame[0]) if len(frame) == 1 else engine.batch(frame)
            if meter is not None:
                s = engine.stats
                if observe:
                    need((s.projected, s.merges) == (meter["projected"], meter["merges"]),
                         "candidate callback count")
                meter.update(projected=s.projected, merges=s.merges, hits=s.hits,
                             reused=s.reused, entries=s.entries)
        return run

    dispatch = dict.fromkeys(prior.METHODS, prior.execute)
    for key, (*_, py, fast) in GROUPS.items():
        dispatch[py] = candidate(accelerator.Accelerator, key == "snapshots")
        dispatch[fast] = candidate(Loaded, key == "snapshots")
    return dispatch


def inspect(name, payloads, answers, dispatch):
    work = prior.inspect(name, payloads, answers)
    for *_, py, fast in GROUPS.values():
        for method in (py, fast):
            direct, observed = {}, {}
            for counter, wrap in ((direct, False), (observed, True)):
                gen = dispatch[method](name, method, payloads[method], counter, wrap)
                prior.exact(list(gen), answers)
            need(direct == observed and direct["projected"] + direct["hits"] + direct["reused"]
                 == work["Full"]["full_items"], "candidate accounting")
            work[method] = direct
        need(work[py] == work[fast], "backend work differs")
    return work


def job(key, name, seed, dispatch, measure):
    initial, frames = prior.scenarios.stream(name, seed)
    docs = prior.scenarios.snapshots(initial, frames)
    check = list(initial)
    for changes, expected in zip(frames, docs[1:], strict=True):
        for a, b, replacement in changes:
            check[a:b] = replacement
        need(tuple(check) == expected, "snapshot mismatch")
    answers = [prior.oracle(name, doc) for doc in docs]
    payloads = (dict.fromkeys(GROUPS["snapshots"], docs)
                | dict.fromkeys(GROUPS["splices"], (initial, frames)))
    order = schedule(key)
    record = dict(order=order, answers=len(docs), initial=len(initial),
                  snapshots=prior.fingerprint(docs), splices=prior.fingerprint((initial, *frames)),
                  replies=prior.fingerprint(answers))
    ns = {method: [] for method in METHODS}
    for row in order if measure else order[:1]:
        for method in row:
            run, payload = dispatch[method], payloads[method]
            if measure:
                gc.collect(0)
                start = tick()
            stream = run(name, method, payload)
            held = [next(stream)]
            if measure:
                first = tick()
            held.extend(stream)
            del stream
            if measure:
                stop = tick()
                ns[method].append([stop - start, first - start])
            prior.exact(held, answers)
            del held
    record["work"] = inspect(name, payloads, answers, dispatch)
    if measure:
        record["ns"] = ns
    return record


def conduct(measure):
    with TemporaryDirectory() as tmp:
        binary = fastedits.build(tmp)
        identity = sha256(binary.read_bytes()).hexdigest()
        dispatch = drivers(fastedits.load(binary))
        jobs = {k: job(k, name, seed, dispatch, measure) for k, (name, seed) in cases().items()}
        need(identity == sha256(binary.read_bytes()).hexdigest(), "binary changed")
        return identity, jobs


def lock():
    fixed = prior.read(LOCK)
    need(fixed.keys() == {"schema", "files", "sequence", "jobs"} and fixed["schema"] == SCHEMA
         and fixed["files"] == sources() and fixed["sequence"] == list(cases())
         and fixed["jobs"].keys() == cases().keys(), "source or stream drift")
    return fixed


def verify(data):
    fixed = lock()
    need(data.keys() == {"schema", "manifest", "runtime", "binary", "sequence", "jobs"}
         and data["schema"] == SCHEMA and data["manifest"] == digest(fixed)
         and data["sequence"] == fixed["sequence"] and data["jobs"].keys() == fixed["jobs"].keys(),
         "schema, lock or coverage")
    prior.runtime(data["runtime"])
    binary = data["binary"]
    need(type(binary) is str and len(binary) == 64 and set(binary) <= set("0123456789abcdef"),
         "binary fingerprint")
    for key, row in data["jobs"].items():
        need(row.get("order") == schedule(key)
             and wire({k: v for k, v in row.items() if k != "ns"}) == wire(fixed["jobs"][key])
             and row.get("ns", {}).keys() == set(METHODS), "inputs, work or schedule " + key)
        for pairs in row["ns"].values():
            need(type(pairs) is list and len(pairs) == 11 and all(type(p) is list and len(p) == 2
                 and type(p[0]) is type(p[1]) is int and 0 < p[1] <= p[0] for p in pairs),
                 "bad duration pairs " + key)
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False, description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    for op in ("freeze", "check", "measure"):
        actions.add_argument("--" + op, action="store_true")
    for op in ("verify", "replay"):
        actions.add_argument("--" + op, nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.measure != bool(args.out):
        parser.error("only --measure takes --out NEW.json")
    if args.freeze:
        need(not LOCK.exists(), "already frozen")
        files = sources()
        _, jobs = conduct(False)
        need(files == sources(), "source changed")
        fixed = dict(schema=SCHEMA, files=files, sequence=list(jobs), jobs=jobs)
        prior.save(LOCK, fixed)
        print("frozen", digest(fixed))
        return
    fixed = lock()
    for path in args.verify or args.replay or ():
        print("verified", digest(verify(prior.read(path))))
    if args.verify:
        return
    if args.measure:
        need(not args.out.exists() and not args.out.is_symlink(), "choose an unused output")
        env = prior.runtime(prior.environment())
        binary, jobs = conduct(True)
        data = dict(schema=SCHEMA, manifest=digest(fixed), runtime=env, binary=binary,
                    sequence=list(jobs), jobs=jobs)
        prior.save(args.out, verify(data))
        print("recorded", digest(data))
    else:
        _, jobs = conduct(False)
        need(fixed == lock() and list(jobs) == fixed["sequence"] and wire(jobs) == wire(fixed["jobs"]),
             "replay mismatch")
        print("checked", len(jobs), "streams")


if __name__ == "__main__":
    main()
