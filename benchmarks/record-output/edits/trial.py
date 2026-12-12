"""Price full JSON replies given a producer's complete edit feed."""
from __future__ import annotations

import argparse
import gc
import json
import os
from pathlib import Path
import platform
import sys
from statistics import median
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path[:0] = [str(STUDY), str(STUDY.parents[1])]
import compare
from compare import trials as t
from speedups import SnapshotEncoder

rebuild = t.module(STUDY, "transfer/measure.py")
CANDIDATES = "BCDEF"
METHODS = ("Direct", "Layout", "Assign", *CANDIDATES)


class Direct:
    """The prepared test data allow these two controls to borrow stable values."""
    writer = rebuild.Fast

    def __init__(self):
        self.values = {}
        self.encode = self.writer().encode

    def apply(self, changes, removed):
        for name in removed:
            self.values.pop(name, None)
        self.values.update(changes)
        return self.encode(self.values)


class Layout(Direct):
    writer = rebuild.Layout


def own(value):
    if type(value) is list:
        return list(map(own, value))
    if type(value) is dict:
        return {k: own(v) for k, v in value.items()}
    return value


class Assign:
    def __init__(self):
        self.table = {}
        self.data = {}
        self.version = 0
        self.encode = SnapshotEncoder().encode

    def apply(self, changes, removed):
        names, values = self.table, self.data
        for name in removed:
            old = names.pop(name, None)
            if old is not None:
                del values[old]
        current = self.version
        for name, value in changes.items():
            old = names.get(name)
            if old is not None:
                del values[old]
            names[name] = current
            values[current] = own(value)
            current += 1
        self.version = current
        return self.encode(names, values)


def factories():
    return {"Direct": Direct, "Layout": Layout, "Assign": Assign,
            **{m: t.module(HERE, m + "/candidate.py").make for m in CANDIDATES}}


def pins():
    files = ("trial.py", "PLAN.md", "../transfer/measure.py", "G/audit.py", "../sources.json",
             "../development.json", "../test-313.json", "../../../speedups/snapshots.py")
    files += tuple(p + "/candidate.py" for p in CANDIDATES)
    sources = {p: t.digest((HERE / p).read_bytes()) for p in files}
    for stage in ("development", "test"):
        record = t.read(STUDY / ("development.json" if stage == "development" else "test-313.json"))
        t.check_header(compare, record, stage)
        sources.update({"../" + f: h for f, h in t.pins(compare, stage).items()})
    return sources


def orders(key):
    mapping = dict(zip(rebuild.METHODS, METHODS, strict=True))
    return [[mapping[method] for method in row] for row in rebuild.orders(key)]


def changes(source):
    previous = {}
    feed = []
    for table, values in source:
        added = {k: values[v] for k, v in table.items() if previous.get(k) != v}
        removed = tuple(k for k in previous if k not in table)
        feed.append((added, removed))
        previous = table
    return feed


def samples(stage):
    path = "development.json" if stage == "development" else "test-313.json"
    original = t.read(STUDY / path)
    for key, source in t.streams(compare, stage):
        original_info, expected = compare.prepare(source, {})
        t.need(original_info == original["cases"][key]["info"], key)
        items = changes(source)
        info = dict(input_sha256=compare.signature(items), output_sha256=original_info["output_sha256"],
                    frames=len(items), bytes=original_info["bytes"], rows=original_info["rows"],
                    edits=sum(len(x) for x, y in items), removals=sum(len(y) for x, y in items))
        yield key, source, items, info, expected


def timed(build, items):
    start = perf_counter_ns()
    apply = build().apply
    replies = [apply(a, b) for a, b in items]
    del apply
    return perf_counter_ns() - start, replies


def choice(record):
    t.need(record["stage"] == "development" and record["python"].startswith("3.13.")
           and record["implementation"] == "CPython", "selection data")
    totals = {p: sum(median(row["ns"][p] for row in case["rounds"][1:])
                     for case in record["cases"].values()) for p in CANDIDATES}
    return dict(selected=min(CANDIDATES, key=lambda p: (totals[p], p)),
                development_sha256=record["sha256"], sums_ns=totals)


def locked():
    record = t.read(HERE / "development.json")
    verify(record, False)
    decision = choice(record)
    t.need(decision == t.read(HERE / "choice.json"), "selection changed")
    return decision


def collect(stage):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "use PYTHONHASHSEED=280173")
    data = dict(sources=pins(), stage=stage, selection=None if stage == "development" else locked(),
                python=platform.python_version(), implementation=platform.python_implementation(),
                system=platform.system(), machine=platform.machine(), hash_seed=t.HASH_SEED, cases={})
    t.need(data["sources"] == t.read(HERE / "sources.json"), "source versions")
    builds = factories()
    for key, source, items, info, expected in samples(stage):
        print(key, file=sys.stderr, flush=True)
        gc.collect()
        rows = []
        for order in orders(key):
            gc.collect(0)
            start = perf_counter_ns()
            generated = changes(source)
            diff = perf_counter_ns() - start
            t.need(compare.signature(generated) == info["input_sha256"], "diff changed")
            del generated
            times = {}
            for p in order:
                gc.collect(0)
                elapsed, outputs = timed(builds[p], items)
                compare.compare(outputs, expected, (key, p))
                t.need(compare.signature(items) == info["input_sha256"], ("mutated feed", key, p))
                del outputs
                times[p] = elapsed
            rows.append(dict(order=order, diff=diff, ns=times, checked=info["output_sha256"]))
        data["cases"][key] = dict(info=info, rounds=rows)
    data["sha256"] = t.fingerprint(data)
    verify(data, False)
    return data


def verify(data, replay=True):
    stage = data["stage"]
    t.need(stage in ("development", "test") and data["hash_seed"] == t.HASH_SEED, "design")
    t.need(data["sources"] == pins() == t.read(HERE / "sources.json"), "source digests")
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"}),
           "record digest")
    t.need(data["selection"] == (None if stage == "development" else locked()), "choice")
    builds = factories()
    t.need(len(data["cases"]) == 2 * len(t.families(stage)) * len(compare.SEEDS[stage]), "count")
    for key, source, items, info, expected in samples(stage):
        case = data["cases"][key]
        t.need(t.wire(info) == t.wire(case["info"]), key)
        for row, order in zip(case["rounds"], orders(key), strict=True):
            t.need(row["order"] == order and set(row["ns"]) == set(METHODS)
                   and row["checked"] == info["output_sha256"], (key, "schedule"))
            t.need(all(type(x) is int and x > 0 for x in [row["diff"], *row["ns"].values()]), "clocks")
        if replay:
            for p, build in builds.items():
                step = build().apply
                compare.compare([step(a, b) for a, b in items], expected, key)
                t.need(compare.signature(items) == info["input_sha256"], (key, p, "mutation"))
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--audit", action="store_true")
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--choose", type=Path)
    mode.add_argument("--measure", choices=("development", "test"))
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.freeze:
        print(json.dumps(pins(), sort_keys=True, indent=2))
    elif args.audit:
        exercise = t.module(HERE, "G/audit.py").exercise
        for method, factory in factories().items():
            if method not in ("Direct", "Layout"):
                print("Checking", method, flush=True)
                print(exercise(factory))
    elif args.verify:
        verify(t.read(args.verify))
        print("All complete replies, clocks, orders and hashes verified.")
    else:
        if not args.out or args.out.exists():
            parser.error("specify a new --out path")
        result = choice(verify(t.read(args.choose))) if args.choose else collect(args.measure)
        t.save(args.out, result)
