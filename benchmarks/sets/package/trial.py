"""Check the installed TopK and four checked controls on the published sets streams."""

import argparse
import gc
from pathlib import Path
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
SETS, BENCH, ROOT = HERE.parents[:3]
sys.path[:0] = [str(BENCH), str(ROOT)]
import bulk_trials as bulk
from bulk_trials import e, t
from speedups import ranking

STUDY = bulk.Study("sets", BENCH)
SCHEMA = "checked-ranking-v1"
METHODS = ("Whole", "Basic", "AP", "Control", "TopK")
PANELS = ("development", "test")
VERSIONS = ("3.13", "3.15")
FILES = ("PLAN.md", "trial.py", "tables.py", "check.py", "../../../speedups/ranking.py")
PRIOR = {
    "sources.json": "1c5ff503647c8a11d7fe88b5250fc829c70d0b483a96cecd0bbba9e3b312bfcf",
    "choice.json": "508fc4b17092e4338a68134e378fef8cf8c6471c06a38ac40c6397437f137aa3",
    "development-313.json": "65561408f447dc599a438909564b3826da24667805acbeaee71f3eb7efd3b5ca",
    "development-315.json": "27dc7848bc72ff07b4680dc314850faf8663410669fc87e8d3095cf143c266aa",
    "test-313.json": "b2f61ddedee6fcd3d14f2bd2fdcd785927e89a899469d154ef10d96fb8a32eba",
    "test-315.json": "3f09e2be02e76a87901c80813144f1828ad095d88ce5f22f0ad0d803d0b5441b",
}


def sources():
    t.need(Path(ranking.__file__).resolve() == (ROOT / "speedups/ranking.py").resolve(),
           "use the package in this checkout")
    t.need(e.pins(SETS, PRIOR) == PRIOR, "earlier recordings changed")
    STUDY.pins("test")
    return e.seal(dict(schema=SCHEMA, sources=e.pins(HERE, FILES), prior=PRIOR))


def check_lock():
    data = t.read(HERE / "sources.json")
    bulk.exact(data, sources(), "source lock")
    return data["sha256"]


def original():
    """Match both earlier runtime records before regenerating each stream once."""
    picked = t.read(SETS / "choice.json")
    t.need(picked["method"] == "AP", "original choice")
    pins = STUDY.pins("test")
    reference = {}
    for panel in PANELS:
        for version in VERSIONS:
            path = SETS / (panel + "-" + version.replace(".", "") + ".json")
            data = t.read(path)
            source = e.unseal(data)
            t.need(source["schema"] == bulk.SCHEMA and source["study"] == "sets"
                   and source["stage"] == panel and source["sources"] == pins
                   and source["runtime"]["python"].startswith(version + "."), path.name)
            bulk.exact(source["seeds"], list(bulk.SEEDS[panel]), "historical seeds")
            bulk.exact(source["choice"], picked if panel == "test" else None, "historical choice")
            if panel == "development" and version == "3.13":
                bulk.exact(bulk.choice(STUDY, data), picked, "selection by product")
            cases = {}
            for key, row in source["cases"].items():
                bulk.checked_times(STUDY, key, row)
                cases[key] = {f: row[f] for f in ("input", "output", "requests", "detail")}
            entry = dict(sequence=source["sequence"], cases=cases)
            bulk.exact(reference.setdefault(panel, entry), entry, path.name + " evidence")
    return reference


def orders(key):
    rows = []
    for i in range(5):
        row = [METHODS[(i + d) % 5] for d in (0, 1, 4, 2, 3)]
        rows.extend((row, row[::-1]))
    rows.sort(key=lambda r: t.fingerprint([key, r]))
    return [list(METHODS), *rows]


def factories(special):
    controls = t.module(SETS, "AV/controls.py")
    return dict(Whole=controls.Whole, Basic=controls.Basic,
                AP=t.module(SETS, "AP/engine.py").make,
                Control=controls.Whole if special is None else special,
                TopK=lambda spec: ranking.TopK(*spec))


def execute(make, external, spec, requests, timed):
    """Call exactly one engine. No later request is supplied to a method early."""
    if timed:
        gc.collect(0)
        start = perf_counter_ns()
    if external:
        ranking._validate_initial(*spec)
    engine = make(spec)
    held = []
    for request in requests:
        if external and not (type(request) is tuple and not request):
            # Only types, uniqueness and bounds affect validation. The initial
            # tuple supplies one old integer per ID with no duplicate index.
            before = ranking._validate_updates(spec[0], request)
            held.append(engine.apply(request))
            del before
        else:
            held.append(engine.apply(request))
        if timed and len(held) == 1:
            first = perf_counter_ns()
    del engine
    if timed:
        stop = perf_counter_ns()
        return [stop - start, first - start], held
    return None, held


def exercise(key, methods, sample, expected, timed):
    t.need(tuple(methods) == METHODS, "factory order")
    schedule = orders(key)
    warmup, series = {}, {name: [] for name in METHODS}
    if timed:
        gc.collect()
    for i, order in enumerate(schedule if timed else schedule[:1]):
        for name in order:
            pair, held = execute(methods[name], name != "TopK", *sample, timed)
            e.compare(held, expected, bulk.stamp, (key, name, "after release"))
            del held
            if timed:
                if i:
                    series[name].append(pair)
                else:
                    warmup[name] = pair
    return dict(order=schedule, ns=series, warmup_ns=warmup) if timed else {}


def clocks(key, row):
    t.need(row["order"] == orders(key), key + " schedule")
    series, warm = row["ns"], row["warmup_ns"]
    t.need(type(series) is type(warm) is dict and set(series) == set(warm) == set(METHODS),
           key + " methods")
    for name in METHODS:
        values = series[name]
        t.need(type(values) is list and len(values) == 10 and
               all(type(p) is list and len(p) == 2 and type(p[0]) is type(p[1]) is int
                   and 0 < p[1] <= p[0] for p in [warm[name], *values]),
               f"{key} {name} clocks")


def collect(action):
    """Use the exact saved generators, descriptors and validator for each panel."""
    prior = original()
    panels = {}
    for panel in PANELS:
        rows = {}
        history = prior[panel]
        for key, sample, special in STUDY.streams(panel):
            info, expected = STUDY.prepare(sample, panel)
            bulk.exact(info, history["cases"][key], key + " reference")
            if action != "verify":
                info.update(exercise(key, factories(special), sample, expected, action == "measure"))
                t.need(bulk.signature(sample) == info["input"], key + " changed input")
            if action == "measure":
                clocks(key, info)
                print(panel, key, "complete", file=sys.stderr, flush=True)
            t.need(key not in rows, "duplicate stream")
            rows[key] = info
        t.need(list(rows) == history["sequence"] and set(rows) == set(history["cases"])
               and len(rows) == (12 if panel == "development" else 22), panel + " coverage")
        panels[panel] = dict(cases=rows, sequence=list(rows), seeds=list(bulk.SEEDS[panel]))
    return panels


def runtime(info):
    e.check_platform(info)
    t.need(info["python"].rsplit(".", 1)[0] in VERSIONS, "use CPython 3.13 or 3.15")


def verify(data, lock, reference):
    record = e.unseal(data)
    t.need(type(record) is dict and set(record) == {"schema", "manifest", "runtime", "panels"}
           and record["schema"] == SCHEMA and record["manifest"] == lock, "header")
    runtime(record["runtime"])
    panels = record["panels"]
    t.need(type(panels) is dict and set(panels) == set(PANELS), "panels")
    for panel in PANELS:
        block, want = panels[panel], reference[panel]
        t.need(type(block) is dict and set(block) == {"seeds", "sequence", "cases"}
               and block["sequence"] == want["sequence"] and type(block["cases"]) is dict
               and block["cases"].keys() == want["cases"].keys(), panel + " coverage")
        bulk.exact(block["seeds"], want["seeds"], panel + " seeds")
        for key, info in want["cases"].items():
            row = block["cases"][key]
            t.need(type(row) is dict and set(row) == set(info) | {"order", "ns", "warmup_ns"}, key)
            bulk.exact({field: row[field] for field in info}, info, key + " evidence")
            clocks(key, row)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    for flag in ("freeze", "check", "measure"):
        mode.add_argument("--" + flag, action="store_true")
    for flag in ("verify", "replay"):
        mode.add_argument("--" + flag, type=Path, nargs="+", metavar="FILE")
    parser.add_argument("--out", type=Path, metavar="NEW.json")
    args = parser.parse_args()
    if not __debug__ or bool(args.out) != args.measure:
        parser.error("enable checks and use --out exactly for --measure")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("choose a new file in an existing directory")
    if args.freeze:
        lock = sources()
        t.save(HERE / "sources.json", lock)
        print(lock["sha256"])
        return
    lock = check_lock()
    if args.measure:
        info = e.platform_info()
        runtime(info)
        panels = collect("measure")
        t.need(check_lock() == lock, "changed sources")
        data = e.seal(dict(schema=SCHEMA, manifest=lock, runtime=info, panels=panels))
        t.save(args.out, data)
        print(data["sha256"])
    elif args.check:
        exercise_api = t.module(SETS, "AU/audit.py").exercise
        print("API audit", exercise_api(lambda spec: ranking.TopK(*spec)))
        collect("replay")
        print("All five checked methods matched the 34 archived streams.")
    else:
        reference = collect("replay" if args.replay else "verify")
        for path in args.verify or args.replay:
            verify(t.read(path), lock, reference)
            print(path.name, "verified")


if __name__ == "__main__":
    main()
