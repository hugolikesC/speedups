"""Select a snapshot engine and replay its transfer to other applications."""
from __future__ import annotations

import argparse
import gc
from math import prod
from pathlib import Path
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import edit_trials as e
from edit_trials import t

DESIGNS = ("T", "U", "V", "W", "X")
METHODS = ("Whole", "Positional", *DESIGNS, "Control")
APPS = ("AC", "AD", "AE", "AF", "AG", "AH", "AI", "AJ", "AK", "AL", "AM")
SEEDS = {"development": (6547231, 2871069), "test": (9136407, 3782451)}
COUNTERS = ("scan_calls", "scanned_bytes", "merge_calls")


def sources():
    common = ["../sequence_trials.py", "../edit_trials.py", "PLAN.md", "trial.py",
              "development.py", "check.py", "Y/analysis.py", "Z/validate.py",
              "AA/audit.py", "AB/controls.py"]
    return e.pins(HERE, common + [name + "/engine.py" for name in DESIGNS])


def extras(stage):
    return e.pins(HERE, [p + "/workload.py" for p in APPS]) if stage == "test" else {}


def general():
    ab = t.module(HERE, "AB/controls.py")
    return {"Whole": ab.Whole, "Positional": ab.Positional,
            **{p: t.module(HERE, p + "/engine.py").make for p in DESIGNS}}


def audit():
    exercise = t.module(HERE, "AA/audit.py").exercise
    for name, make in general().items():
        print(name, exercise(make), flush=True)


def streams(stage):
    if stage == "development":
        development = t.module(HERE, "development.py")
        for seed in SEEDS[stage]:
            cases = development.cases(seed)
            t.need(tuple(cases) == development.PROFILES, "development profiles")
            for label, sample in cases.items():
                yield f"{label}/{seed}", sample, t.module(HERE, "AB/controls.py").Whole
    else:
        for letter in APPS:
            app = t.module(HERE, letter + "/workload.py")
            for seed in SEEDS[stage]:
                cases = app.cases(seed)
                t.need(type(cases) is dict and len(cases) == 1, letter)
                label, = cases
                t.need(re.fullmatch("[a-z]+(?:-[a-z]+){1,2}", label), "application name")
                yield f"{letter}/{label}/{seed}", cases[label], app.special


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def compare(got, expected, label):
    t.need(len(got) == len(expected), (label, "reply count"))
    for i, (a, b) in enumerate(zip(got, expected)):
        t.need(same(a, b), (label, "answer", i))


def run(make, sample):
    scan, merge, docs = sample
    engine = make(scan, merge)
    out = [engine.apply(data) for data in docs]
    del engine
    return out


def timed(make, sample):
    scan, merge, docs = sample
    rest = iter(docs)
    first = next(rest)
    gc.collect(0)
    start = perf_counter_ns()
    engine = make(scan, merge)
    replies = [engine.apply(first)]
    ready = perf_counter_ns()
    for data in rest:
        replies.append(engine.apply(data))
    del engine
    stop = perf_counter_ns()
    return [stop - start, ready - start], replies


def observed(make, sample, expected, label):
    """Second, independent accounting pass on the original callback semantics."""
    scan, merge, docs = sample
    calls = total = joins = 0

    def counted(data):
        nonlocal calls, total
        calls += 1
        total += len(data)
        return scan(data)

    def combined(a, b):
        nonlocal joins
        joins += 1
        return merge(a, b)

    compare(run(make, (counted, combined, docs)), expected, label)
    return dict(scan_calls=calls, scanned_bytes=total, merge_calls=joins)


def exercise(key, makers, sample, expected):
    order = e.orders(key, METHODS)
    times = {name: [] for name in METHODS}
    gc.collect()
    for index, row in enumerate(order):
        for name in row:
            clocks, replies = timed(makers[name], sample)
            compare(replies, expected, (key, name, index))
            del replies
            if index:
                times[name].append(clocks)
    return dict(order=order, ns=times)


def cases(stage, action):
    analysis = t.module(HERE, "Y/analysis.py")
    validator = t.module(HERE, "Z/validate.py")
    methods = general()
    seen = set()
    for key, sample, control in streams(stage):
        t.need(key not in seen, "duplicate stream")
        seen.add(key)
        scan, merge, docs = sample
        stamp = e.answers(docs, bytes)
        expected = validator.validate(sample)
        t.need(type(expected) is list and len(expected) == len(docs), key)
        compare([scan(data) for data in docs], expected, key)
        row = dict(documents=len(docs), total_bytes=sum(map(len, docs)), max_bytes=max(map(len, docs)),
                   input=stamp, output=e.answers(expected, validator.summary_bytes),
                   detail=analysis.describe(sample))
        makers = dict(methods, Control=control)
        if action == "measure":
            row.update(exercise(key, makers, sample, expected))
        elif action != "verify":
            for label, make in makers.items():
                compare(run(make, sample), expected, (key, label))
        work = row["work"] = {}
        for label, make in makers.items():
            counts = work[label] = analysis.account(make, sample)
            t.need(type(counts) is dict and all(type(counts[k]) is int and counts[k] >= 0
                   for k in COUNTERS), (key, label, "work"))
            if action != "verify":
                observed_counts = observed(make, sample, expected, (key, label))
                t.need(all(counts[k] == observed_counts[k] for k in COUNTERS), (key, label, counts))
        t.need(work["Whole"]["scanned_bytes"] == row["total_bytes"], (key, "Whole bytes"))
        t.need(e.answers(docs, bytes) == stamp, "mutated document sequence")
        yield key, row
    t.need(len(seen) == (12 if stage == "development" else 22), "stream count")


def select(cases):
    products = {m: prod(e.twice_median(row, m) for row in cases.values()) for m in DESIGNS}
    return min(DESIGNS, key=lambda m: (products[m], m)), products


def choice(data):
    record = e.unseal(data)
    e.check_platform(record["runtime"])
    t.need(record["stage"] == "development" and record["runtime"]["python"].startswith("3.13.")
           and record["choice"] is None and record["sources"] == sources(), "3.13 development")
    profiles = t.module(HERE, "development.py").PROFILES
    keys = {f"{label}/{seed}" for label in profiles for seed in SEEDS["development"]}
    t.need(set(record["cases"]) == keys and len(keys) == 12, "selection streams")
    for key, item in record["cases"].items():
        e.check_times(key, item, METHODS)
    method, products = select(record["cases"])
    return dict(method=method, sha256=record["sources"][method + "/engine.py"],
                development=data["sha256"], products=products)


def fixed(stage):
    t.need(stage in SEEDS and sources() == t.read(HERE / "sources.json"), "frozen sources")
    if stage == "development":
        return None
    pick = choice(t.read(HERE / "development-313.json"))
    t.need(t.wire(pick) == t.wire(t.read(HERE / "choice.json")), "changed choice")
    return pick


def verify(data, replay=False):
    record = e.unseal(data)
    t.need(set(record) == {"stage", "runtime", "choice", "sources", "cases"}, "record fields")
    stage = record["stage"]
    t.need(t.wire(record["choice"]) == t.wire(fixed(stage)), "selection")
    t.need(record["sources"] == {**sources(), **extras(stage)}, "source identities")
    e.check_platform(record["runtime"])
    items = record["cases"]
    t.need(type(items) is dict and len(items) == (12 if stage == "development" else 22), "cases")
    for key, row in items.items():
        e.check_times(key, row, METHODS)
    for key, expected in cases(stage, "replay" if replay else "verify"):
        row = items[key]
        t.need(set(row) == set(expected) | {"order", "ns"}, (key, "fields"))
        t.need(t.wire(expected) == t.wire({k: row[k] for k in expected}), (key, "replay"))
    return record


def measure(stage):
    runtime = e.platform_info()
    pick = fixed(stage)
    pins = {**sources(), **extras(stage)}
    results = {}
    for key, row in cases(stage, "measure"):
        results[key] = row
        print(key, *(f"{m}={e.twice_median(row, m)/2e6:.3f}" for m in METHODS), flush=True)
    t.need(pins == {**sources(), **extras(stage)}, "source changed while running")
    return e.seal(dict(stage=stage, runtime=runtime, choice=pick, sources=pins, cases=results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--audit", action="store_true")
    mode.add_argument("--check", choices=SEEDS)
    mode.add_argument("--measure", choices=SEEDS)
    mode.add_argument("--choose", type=Path)
    for flag in ("verify", "replay"):
        mode.add_argument("--" + flag, type=Path, nargs="+")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not __debug__ or bool(args.measure or args.choose) != bool(args.out):
        parser.error("enable checks and specify --out only with --measure or --choose")
    if args.out and args.out.exists():
        parser.error("choose a new output path")
    if args.freeze:
        t.save(HERE / "sources.json", sources())
    elif args.audit:
        audit()
    elif args.check:
        if args.check == "test" or (HERE / "sources.json").exists():
            fixed(args.check)
        for key, result in cases(args.check, "check"):
            print(key, result["documents"], result["output"][:12], flush=True)
    elif args.measure:
        data = measure(args.measure)
        verify(data)
        t.save(args.out, data)
    elif args.choose:
        data = t.read(args.choose)
        verify(data, True)
        pick = choice(data)
        t.save(args.out, pick)
        print("Selected", pick["method"])
    else:
        for path in args.verify or args.replay:
            record = verify(t.read(path), bool(args.replay))
            print(path.name, len(record["cases"]), "streams checked", flush=True)


if __name__ == "__main__":
    main()
