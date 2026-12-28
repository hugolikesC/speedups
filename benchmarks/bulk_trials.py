"""Freeze, check, measure, select and replay the sets, runs and lookups trials."""

import argparse
import gc
from math import prod
from pathlib import Path
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import edit_trials as e
from edit_trials import t

GROUPS = {
    "sets": "AN AO AP AQ AR AS AT AU AV AW AX AY AZ BA BB BC BD BE BF BG",
    "runs": "BH BI BJ BK BL BM BN BO BP BQ BR BS BT BU BV BW BX BY BZ CA",
    "lookups": "CB CC CD CE CF CG CH CI CJ CK CL CM CN CO CP CQ CR CS CT CU",
}
SEEDS = {"development": (346121, 680213), "test": (796553, 503111)}
SCHEMA = "bulk-trials-v1"


def exact(actual, expected, why):
    t.need(t.wire(actual) == t.wire(expected), why)


def plain(obj):
    """Only built-in tuples, ordinary integers and None have valid reply trees."""
    return obj is None or type(obj) is int or (type(obj) is tuple and all(map(plain, obj)))


def stamp(reply):
    t.need(type(reply) is tuple and plain(reply), "invalid reply type")
    return ascii(reply).encode("ascii")


def signature(sample):
    return t.digest(ascii(sample).encode("ascii"))


def budget(study, spec, requests, replies):
    """Additional constraints on generated applications, beyond general input validity."""
    t.need(64 <= len(requests) <= 100, "application length")
    if study == "sets":
        scores, k = spec
        t.need(2048 <= len(scores) <= 12288 and 1 <= k <= 1024
               and sum(map(len, requests)) <= 160_000 and () in requests
               and any(scores[i] != v for r in requests for i, v in r), "sets workload")
    elif study == "runs":
        moves, costs = spec
        counts = [c for _, runs in requests for _, c in runs]
        t.need(2 <= len(moves) <= 96 and 1 <= len(costs[0]) <= 16
               and all(len(runs) <= 64 for _, runs in requests)
               and len({s for s, _ in requests}) >= 2 and 0 in counts
               and 100_000 <= sum(counts) <= 1_000_000, "runs workload")
    else:
        spans = [b-a for r in requests for a, b in r]
        t.need(1024 <= len(spec) <= 16384 and max(map(len, requests)) <= 80
               and 100_000 <= sum(spans) <= 5_000_000 and 0 in spans
               and any(a < b and v in spec[i+1:b] for r, reply in zip(requests, replies)
                       for (a, b), (v, i) in zip(r, reply, strict=True)), "lookups workload")


class Study:
    def __init__(self, name, root=HERE):
        self.name = name
        self.folder = root / name
        letters = GROUPS[name].split()
        self.designs = tuple(letters[:5])
        self.analyst, self.validator, self.audit, self.controls = letters[5:9]
        self.apps = letters[9:]
        self.methods = ("Whole", "Basic", *self.designs, "Control")
        self.common = ["../" + f for f in ("sequence_trials.py", "edit_trials.py",
                       "bulk_trials.py", "bulk_tables.py", "BULK.md")]
        self.common += ["PLAN.md", "development.py", self.analyst + "/analysis.py",
                        self.validator + "/validate.py", self.audit + "/audit.py",
                        self.controls + "/controls.py", *(k + "/engine.py" for k in self.designs)]
        self.held = [k + "/workload.py" for k in self.apps]
        self.manifest = self.folder / "sources.json"

    def freeze(self, held):
        # Never import a workload here. Only its relative name and hash go into the manifest.
        pins = {**e.pins(self.folder, self.common), **e.pins(held or self.folder, self.held)}
        t.save(self.manifest, pins)

    def pins(self, stage):
        pins = t.read(self.manifest)
        t.need(type(pins) is dict and set(pins) == set(self.common + self.held)
               and all(re.fullmatch("[0-9a-f]{64}", h) for h in pins.values()), "manifest")
        names = self.common + (self.held if stage == "test" else [])
        t.need(e.pins(self.folder, names) == {k: pins[k] for k in names}, "changed sources")
        return pins

    def controls_and_engines(self):
        c = t.module(self.folder, self.controls + "/controls.py")
        return dict(Whole=c.Whole, Basic=c.Basic,
                    **{k: t.module(self.folder, k + "/engine.py").make for k in self.designs})

    def streams(self, stage):
        for app in self.apps if stage == "test" else (None,):
            src = t.module(self.folder, app + "/workload.py" if app else "development.py")
            for seed in SEEDS[stage]:
                cases = src.cases(seed)
                t.need(type(cases) is dict and len(cases) == (1 if app else 6), "case count")
                for name, sample in sorted(cases.items()):
                    pattern = r"[a-z]+(?:-[a-z]+){1,2}" if app else r"[a-zA-Z0-9_+=.-]+"
                    t.need(type(name) is str and re.fullmatch(pattern, name), "case name")
                    key = (app + "/" if app else "") + f"{name}/{seed}"
                    yield key, sample, src.special if app else None

    def prepare(self, sample, stage):
        t.need(type(sample) is tuple and len(sample) == 2, "sample")
        spec, requests = sample
        t.need(type(spec) is tuple and plain(spec) and type(requests) is list and requests
               and all(type(r) is tuple and plain(r) for r in requests), "input types")
        before = signature(sample)
        detail = t.module(self.folder, self.analyst + "/analysis.py").describe(sample)
        t.need(type(detail) is dict and all(type(k) is str and type(v) is int
               for k, v in detail.items()), "analysis fields")
        expected = t.module(self.folder, self.validator + "/validate.py").validate(sample)
        t.need(type(expected) is list and len(expected) == len(requests), "reference length")
        stamps = list(map(stamp, expected))
        if stage == "test":
            budget(self.name, spec, requests, expected)
        t.need(before == signature(sample), "input changed by analysis or validation")
        return dict(detail=detail, requests=len(requests), input=before,
                    output=e.answers(stamps, bytes)), stamps


def audit(study):
    if study.manifest.exists():
        study.pins("development")
    exercise = t.module(study.folder, study.audit + "/audit.py").exercise
    for name, make in study.controls_and_engines().items():
        t.need(exercise(make) is not False, f"{name} audit")
        print(name, "audit passed", flush=True)


def timed(make, spec, requests):
    gc.collect(0)
    start = perf_counter_ns()
    engine = make(spec)
    stream = iter(requests)
    held = [engine.apply(next(stream))]
    first = perf_counter_ns()
    for request in stream:
        held.append(engine.apply(request))
    del engine
    end = perf_counter_ns()
    return [end - start, first - start], held


def exercise(key, methods, sample, expected, measure):
    spec, requests = sample
    schedule = e.orders(key, methods)
    times = {name: [] for name in methods}
    warmup = {}
    if measure:
        gc.collect()
    for index, row in enumerate(schedule if measure else schedule[:1]):
        for name in row:
            make = methods[name]
            if measure:
                pair, held = timed(make, spec, requests)
                if index:
                    times[name].append(pair)
                else:
                    warmup[name] = pair
            else:
                engine = make(spec)
                held = []
                for request, want in zip(requests, expected, strict=True):
                    held.append(engine.apply(request))
                    t.need(stamp(held[-1]) == want, (key, name, "immediate", len(held)))
                del engine
            e.compare(held, expected, stamp, (key, name, "retained"))
            del held
    return dict(order=schedule, ns=times, warmup_ns=warmup) if measure else {}


def evidence(study, stage, action):
    general = None if action == "verify" else study.controls_and_engines()
    for key, sample, special in study.streams(stage):
        info, expected = study.prepare(sample, stage)
        if general is not None:
            factories = dict(general, Control=special if stage == "test" else general["Whole"])
            t.need(tuple(factories) == study.methods, "factory order")
            info.update(exercise(key, factories, sample, expected, action == "measure"))
            t.need(signature(sample) == info["input"], (key, "changed input"))
        yield key, info


def choice(study, data):
    record = e.unseal(data)
    t.need(record["stage"] == "development" and record["runtime"]["python"].startswith("3.13."),
           "choose on CPython 3.13 development")
    products = {k: prod(e.twice_median(row, k) for row in record["cases"].values())
                for k in study.designs}
    pick = min(study.designs, key=lambda k: (products[k], k))
    return dict(study=study.name, method=pick, sha256=record["sources"][pick + "/engine.py"],
                development=data["sha256"], products=products)


def locked(study):
    data = t.read(study.folder / "development-313.json")
    t.need(e.unseal(data)["stage"] == "development", "missing development choice input")
    verify(study, data)
    pick = choice(study, data)
    exact(t.read(study.folder / "choice.json"), pick, "changed selection")
    return pick


def checked_times(study, key, row):
    t.need(type(row["ns"]) is dict and all(type(series) is list and
           all(type(pair) is list and len(pair) == 2 for pair in series)
           for series in row["ns"].values()), key + " time fields")
    e.check_times(key, row, study.methods)
    warm = row["warmup_ns"]
    t.need(type(warm) is dict and set(warm) == set(study.methods), key + " warmup")
    for pair in warm.values():
        t.need(type(pair) is list and len(pair) == 2 and all(type(x) is int for x in pair)
               and 0 < pair[1] <= pair[0], key + " warmup clock")


def measure(study, stage):
    runtime = e.platform_info()
    pick = locked(study) if stage == "test" else None
    pins = study.pins(stage)
    rows = {}
    for key, row in evidence(study, stage, "measure"):
        checked_times(study, key, row)
        t.need(key not in rows, "duplicate stream")
        rows[key] = row
        print(key, "complete", file=sys.stderr, flush=True)
    t.need(study.pins(stage) == pins, "sources changed during collection")
    return e.seal(dict(schema=SCHEMA, study=study.name, stage=stage, runtime=runtime, sources=pins,
                       choice=pick, seeds=list(SEEDS[stage]), sequence=list(rows), cases=rows))


def verify(study, data, replay=False):
    record = e.unseal(data)
    fields = {"schema", "study", "stage", "runtime", "sources", "choice", "seeds", "sequence", "cases"}
    t.need(type(record) is dict and set(record) == fields and record["schema"] == SCHEMA
           and record["study"] == study.name, "record fields")
    stage = record["stage"]
    t.need(stage in SEEDS and record["sources"] == study.pins(stage), "frozen manifest")
    exact(record["seeds"], list(SEEDS[stage]), "seeds")
    exact(record["choice"], locked(study) if stage == "test" else None, "fixed choice")
    e.check_platform(record["runtime"])
    rows = record["cases"]
    names = []
    for key, info in evidence(study, stage, "replay" if replay else "verify"):
        names.append(key)
        row = rows[key]
        t.need(type(row) is dict and set(row) == set(info) | {"order", "ns", "warmup_ns"}, key)
        exact({k: row[k] for k in info}, info, key + " evidence")
        checked_times(study, key, row)
    t.need(len(names) == len(rows) == (12 if stage == "development" else 22)
           and record["sequence"] == names, "case sequence")
    return record


def report(study):
    import bulk_tables
    records = {}
    pick = locked(study)
    for stage in SEEDS:
        for version in ("3.13", "3.15"):
            file = stage + "-" + version.replace(".", "") + ".json"
            data = t.read(study.folder / file)
            record = verify(study, data)
            t.need(record["stage"] == stage and record["runtime"]["python"].startswith(version+"."),
                   file + " stage or runtime")
            records[stage, version] = data
    bulk_tables.render(study, records, pick)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("study", choices=GROUPS)
    cmd = parser.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "audit", "report"):
        cmd.add_argument("--" + name, action="store_true")
    for name in ("check", "measure"):
        cmd.add_argument("--" + name, choices=SEEDS)
    for name in ("verify", "replay"):
        cmd.add_argument("--" + name, type=Path, nargs="+")
    cmd.add_argument("--choose", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--held-directory", type=Path)
    args = parser.parse_args()
    if not __debug__ or bool(args.out) != bool(args.measure or args.choose):
        parser.error("enable checks and use --out only for --measure and --choose")
    if args.held_directory and not args.freeze:
        parser.error("--held-directory applies only to --freeze")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("choose a new output path in an existing directory")
    study = Study(args.study)
    try:
        if args.freeze:
            study.freeze(args.held_directory)
        elif args.audit:
            audit(study)
        elif args.check:
            if args.check == "test":
                locked(study)
            if study.manifest.exists() or args.check == "test":
                study.pins(args.check)
            for key, info in evidence(study, args.check, "check"):
                print(key, info["requests"], info["output"][:12], flush=True)
        elif args.measure:
            data = measure(study, args.measure)
            verify(study, data)
            t.save(args.out, data)
        elif args.choose:
            data = t.read(args.choose)
            verify(study, data, True)
            pick = choice(study, data)
            t.save(args.out, pick)
            print("Selected", pick["method"])
        elif args.report:
            report(study)
        else:
            for path in args.verify or args.replay:
                record = verify(study, t.read(path), bool(args.replay))
                print(path.name, len(record["cases"]), "streams verified", flush=True)
    except (KeyError, ValueError, TypeError, OSError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
