"""Time full application streams against hand-written implementations."""
from __future__ import annotations

import argparse
import gc
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
GRAPH = HERE.parent / "graph-edits"
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1])]
import sequence_trials as t
from speedups import SnapshotEncoder
import writers

graph = t.module(GRAPH, "compare.py")
adapter = t.module(HERE, "A/adapter.py")
audit = t.module(HERE, "H/audit.py")
METHODS = ("Hand", "Reachable", "Sweep", "Ordered", "Unchanged", "Versioned", "Fragments", "Blocks")
WRITERS = dict(Reachable=writers.Whole, Sweep=writers.Whole, Ordered=writers.Whole,
               Unchanged=writers.Unchanged, Versioned=lambda names: adapter.make(SnapshotEncoder, names),
               Fragments=writers.Fragments, Blocks=writers.Blocks)
SEEDS = (988007, 156749)
FAMILIES = "IJKLMNOPQRS"
PRIMARY = "Fragments"


def pins():
    files = ("PLAN.md", "trial.py", "writers.py", "A/adapter.py", "H/audit.py",
             "../graph-edits/choice.json", "../graph-edits/development.json",
             "../graph-edits/sources.json", "../../speedups/snapshots.py")
    algorithms = t.pins(graph)
    t.need(algorithms == t.read(GRAPH / "sources.json"), "changed graph implementations")
    t.need(t.locked(graph)["selected"] == "F", "choice")
    return {**{"../graph-edits/" + f: h for f, h in algorithms.items()},
            **{f: t.digest((HERE / f).read_bytes()) for f in files}}


def sources():
    current = pins()
    t.need(current == t.read(HERE / "sources.json"), "methods")
    for label in FAMILIES:
        f = label + "/app.py"
        current[f] = t.digest((HERE / f).read_bytes())
    return current


def orders(key):
    to_plan = dict(zip([*graph.DIRECT, *t.CANDIDATES], METHODS, strict=True))
    return [[to_plan[m] for m in row] for row in t.orderings(graph, key)]


def programs():
    builds = t.factories(graph)
    selected = t.locked(graph)["selected"]
    return {"Reachable": builds["Reachable"], "Sweep": builds["A"], "Ordered": builds[selected]}


def signature(case):
    initial, nodes, targets, names, frames = case
    deps = tuple(parents for _, parents in nodes)
    return t.digest(ascii((initial, deps, targets, names, frames)).encode("ascii"))


def bind(key, builds, case, hand):
    initial, nodes, targets, names, _ = case
    if key == "Hand":
        return hand(initial, names).apply
    graph_factory = builds[key] if key in builds else builds["Ordered"]
    apply = graph_factory(initial, nodes, targets).apply
    encode = WRITERS[key](names).encode
    return lambda changes: encode(apply(changes))


def timed(method, builds, case, hand):
    frames = iter(case[-1])
    start = perf_counter_ns()
    step = bind(method, builds, case, hand)
    first = step(next(frames))
    split = perf_counter_ns()
    result = [first]
    result.extend(map(step, frames))
    del step
    return [split - start, perf_counter_ns() - start], result


def match(result, expected, note):
    t.need(result == expected and all(type(r) is bytes for r in result), (note, "reply mismatch"))


def work(build, case, expected):
    initial, nodes, targets, names, frames = case
    calls = 0

    def instrument(fn):
        def counted(*args):
            nonlocal calls
            calls += 1
            return fn(*args)
        return counted

    wrapped = tuple((instrument(fn), parents) for fn, parents in nodes)
    step = build(initial, wrapped, targets).apply
    writer = writers.Whole(names)
    match([writer.encode(step(e)) for e in frames], expected, "counted graph")
    return calls


def prepare(key, case, builds, hand):
    fingerprint = signature(case)
    expected = audit.exercise(case, hand)
    initial, nodes, targets, names, frames = case
    calls = {name: work(build, case, expected) for name, build in builds.items()}
    t.need(fingerprint == signature(case), (key, "input mutation"))
    spec = dict(input_sha256=fingerprint, output_sha256=t.digest(b"".join(expected)),
                inputs=len(initial), nodes=len(nodes), edges=sum(len(p) for _, p in nodes),
                targets=len(targets), frames=len(frames), writes=sum(map(len, frames)),
                bytes=sum(map(len, expected)), calls=calls,
                same=sum(a == b for a, b in zip(expected, expected[1:])))
    return spec, expected


def streams():
    for label in FAMILIES:
        app = t.module(HERE, label + "/app.py")
        for seed in SEEDS:
            yield f"{label}/{seed}", app.case(seed), app.direct


def collect():
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "use PYTHONHASHSEED=280173")
    record = dict(sources=sources(), choice=t.locked(graph), hash_seed=t.HASH_SEED,
                  seeds=list(SEEDS), primary=PRIMARY, python=platform.python_version(),
                  system=platform.system(), machine=platform.machine(),
                  implementation=platform.python_implementation(), cases={})
    builds = programs()
    for key, case, hand in streams():
        print(key, file=sys.stderr, flush=True)
        info, expected = prepare(key, case, builds, hand)
        rounds = []
        gc.collect()
        for order in orders(key):
            times = {}
            for method in order:
                gc.collect(0)
                ns, replies = timed(method, builds, case, hand)
                match(replies, expected, (key, method))
                t.need(signature(case) == info["input_sha256"], (key, "mutation", method))
                times[method] = ns
                del replies
            rounds.append(dict(order=order, ns=times, checked=info["output_sha256"]))
        record["cases"][key] = dict(info=info, rounds=rounds)
    record["sha256"] = t.fingerprint(record)
    return record


def verify(data, replay=False):
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"}),
           "record digest")
    t.need(data["sources"] == sources() and data["choice"] == t.locked(graph), "versions")
    t.need(data["hash_seed"] == t.HASH_SEED and data["seeds"] == list(SEEDS)
           and data["primary"] == PRIMARY, "design")
    for k in ("python", "machine", "system", "implementation"):
        t.need(type(data[k]) is str and data[k], k)
    builds = programs()
    t.need(len(data["cases"]) == len(SEEDS) * len(FAMILIES), "case count")
    for key, case, hand in streams():
        item = data["cases"][key]
        spec, expected = prepare(key, case, builds, hand)
        t.need(t.wire(spec) == t.wire(item["info"]), (key, "inputs or answers"))
        for row, order in zip(item["rounds"], orders(key), strict=True):
            t.need(row["order"] == order and set(row["ns"]) == set(METHODS)
                   and row["checked"] == spec["output_sha256"], (key, "schedule"))
            for early, total in row["ns"].values():
                t.need(type(early) is type(total) is int and 0 < early < total, "clock")
        if replay:
            for method in METHODS:
                step = bind(method, builds, case, hand)
                match(list(map(step, case[-1])), expected, (key, method))
                t.need(signature(case) == spec["input_sha256"], (key, method, "mutation"))
                del step
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--out", type=Path)
    opts = parser.parse_args()
    if opts.freeze:
        print(json.dumps(pins(), sort_keys=True, indent=2))
    elif opts.verify:
        verify(t.read(opts.verify), replay=True)
        print("Reproduced all full replies and verified every clock and order.")
    else:
        if opts.out.exists():
            parser.error("supply a new output path")
        record = collect()
        verify(record)
        t.save(opts.out, record)


if __name__ == "__main__":
    main()
