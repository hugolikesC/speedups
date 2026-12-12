"""Test the preselected native method against direct, bounded and unbounded references."""
from __future__ import annotations

import argparse
from collections import OrderedDict
from copy import deepcopy
from functools import cache
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import runner as n
from runner import m, require, t

NEW = "CDEFGHIJKLMN"
STAGES = ("apps", "familiar")
SEEDS = (325741, 918353)
CONTROLS = ("direct", "lru", "larger")
METHODS = (*CONTROLS, "unlimited", "chain")


def read(path):
    return n.read(HERE / path)


def module(name):
    return m.load("native/confirmation/" + name + ".py")


def pins():
    paths = ["drive.py", "PLAN.md", "A/check.py", "B/bounds.py", "P/audit.py", "S/audit.py"]
    paths.extend(f"{letter}/{file}.py" for letter in NEW for file in ("cases", "check"))
    fixed = {path: sha256((HERE / path).read_bytes()).hexdigest() for path in paths}
    require("chain" in n.roster(), "native admission")
    fixed["../sources.json"] = sha256((HERE.parent / "sources.json").read_bytes()).hexdigest()
    return fixed


def inputs(stage, seed):
    if stage == "familiar":
        yield from m.inputs("apps", seed)
        return
    require(stage == "apps" and seed in SEEDS, "unrecognized split or seed")
    for letter in NEW:
        pair = list(module(letter + "/cases").cases(seed))
        require(len(pair) == 2, "need a pair for " + letter)
        for name, fn, batches in pair:
            require(name.startswith(letter.lower() + "-") and callable(fn), "unexpected input")
            yield name, fn, batches


def unlimited(fn, batches, _limit):
    evaluate = cache(fn)
    for row in batches:
        yield list(map(evaluate, row))


def methods(chain, k, p):
    """Charge each method for a new cache. Give the larger control P in advance."""
    return {"direct": (m.CONTROLS["direct"], k), "lru": (m.CONTROLS["lru"], k),
            "larger": (m.CONTROLS["lru"], p), "unlimited": (unlimited, None),
            "chain": (chain, k)}


def expected_calls(batches, k):
    """List-by-list misses for each rule, including their exact order."""
    history = OrderedDict()
    scratch, ordinary, peak = [], [], 1
    for batch in batches:
        incoming = set(history)
        peak = max(peak, len(incoming.union(batch)))
        scratch.append([key for key in dict.fromkeys(batch) if key not in incoming])
        misses = []
        for key in batch:
            if key in history:
                history.move_to_end(key)
            else:
                misses.append(key)
                history[key] = None
                if len(history) > k:
                    history.popitem(last=False)
        ordinary.append(misses)
    # Recompute the larger LRU from scratch at the maximum for this stream.
    larger = [row for _, row in m.check.limits(batches, peak)]
    seen = set()
    once = []
    for batch in batches:
        once.append([key for key in dict.fromkeys(batch) if key not in seen])
        seen.update(batch)
    traces = dict(direct=batches, lru=ordinary, larger=larger, unlimited=once, chain=scratch)
    require(all(set(a) <= set(b) for a, b in zip(larger, scratch, strict=True)), "peak bound")
    return peak, traces


def work(traces):
    distinct = sum(map(len, traces["unlimited"]))
    return {key: [sum(map(len, rows)), distinct] for key, rows in traces.items()}


def validate(run, limit, fn, batches, truth, trace):
    """Check the actual order of evaluations, laziness, freshness and every output."""
    advances, calls = 0, []

    def source():
        nonlocal advances
        for row in batches:
            advances += 1
            yield row
        advances += 1

    def observed(key):
        calls.append(key)
        return fn(key)

    out = iter(run(observed, source(), limit))
    got = []
    used = set(map(id, batches))
    for i, (want, needed) in enumerate(zip(truth, trace, strict=True), 1):
        row = next(out)
        require(advances == i and calls == needed, "wrong call trace or read ahead")
        require(id(row) not in used and m.check.same(row, want), "output or sharing error")
        got.append(row)
        used.add(id(row))
        calls.clear()
    marker = object()
    require(next(out, marker) is marker and not calls, "unexpected final activity")
    require(advances == len(batches) + 1 and all(
        m.check.same(row, answer) for row, answer in zip(got, truth, strict=True)), "mutation")


def identify(name, batches, truth, k):
    peak, traces = expected_calls(batches, k)
    counts = work(traces)
    info = dict(name=name, frames=len(batches), outputs=sum(map(len, batches)), peak=peak,
                work=counts, answer_sha256=m.fingerprint(batches, truth))
    require(info["outputs"] > 0, "empty workload")
    return info, traces


def lru_calls(batches, limit):
    return sum(len(row) for _, row in m.check.limits(batches, limit))


def catalog():
    """Use two separate implementations to check capacities and call minima."""
    pa, bb, aa = module("P/audit"), module("B/bounds"), module("A/check")
    result = {"sources": pins(), "streams": {}}
    for stage in STAGES:
        for seed in SEEDS:
            for k in m.CAPS:
                rows = []
                for name, fn, batches in inputs(stage, seed):
                    truth = m.check.expected(fn, batches)
                    info, _ = identify(name, batches, truth, k)
                    require(truth == m.check.expected(fn, batches), "determinism")
                    known = {key: pair[0] for key, pair in info["work"].items()}
                    require(pa.counts(batches, k) == {**known, "peak": info["peak"]}, "oracle")
                    stats = bb.analyze(batches, k)
                    require(stats["peak"] == info["peak"] and stats["calls"] == known["chain"]
                            and stats["lru"] == known["lru"]
                            and 1 <= stats["required"] <= info["peak"], "capacity")
                    size = stats["required"]
                    require(lru_calls(batches, size) <= known["chain"]
                            and (size == 1 or lru_calls(batches, size - 1) > known["chain"]),
                            "minimum")
                    required, peak, witness = aa.threshold(batches, k)
                    word = [key for row in batches for key in row]
                    hits, test_peak = aa.delayed_hits(batches, k)
                    require(test_peak == peak == info["peak"]
                            and size <= max(1, required) and required <= peak, "hit bound")
                    require(hits & ~aa.ordinary_hits(word, required) == 0, "lost hit")
                    if required:
                        lost = hits & ~aa.ordinary_hits(word, required - 1)
                        require(witness is not None and lost & (1 << witness), "witness missing")
                    info.update(required=size, preserve=required)
                    rows.append(info)
                size = 24 if stage == "apps" else 12
                require(len(rows) == len({c["name"] for c in rows}) == size, "workload set")
                result["streams"][f"{stage}-{k}-{seed}"] = rows
    return result


def observed(case, k, chain, reference, rng=None):
    name, fn, batches = case
    saved = deepcopy(batches)
    truth = m.check.expected(fn, batches)
    info, traces = identify(name, batches, truth, k)
    info.update(required=reference["required"], preserve=reference["preserve"])
    require(info == reference, "input, answer or work mismatch " + name)
    choices = methods(chain, k, info["peak"])
    require(tuple(choices) == METHODS, "method order")
    for key, (run, limit) in choices.items():
        validate(run, limit, fn, batches, truth, traces[key])
        require(saved == batches, "mutated requests")
    del traces
    if rng is None:
        return
    info["rounds"] = clocks(choices, fn, batches, saved, truth, rng)
    return info


def clocks(choices, fn, batches, saved, truth, rng):
    """Measure full cold streams. The same loop also times supplementary controls."""
    rounds = []
    for timed, order in m.blocked_orders(tuple(choices), rng):
        elapsed = {}
        for key in order:
            run, limit = choices[key]
            start = perf_counter_ns()
            output = list(run(fn, iter(batches), limit))
            elapsed[key] = perf_counter_ns() - start
            require(len(output) == len(truth) == len(set(map(id, output)))
                    and all(m.check.same(a, b) for a, b in zip(output, truth, strict=True))
                    and saved == batches, "invalid timed answer")
            del output
        if timed:
            rounds.append(dict(order=order, ns=elapsed))
    return rounds


def references(stage, seed, k):
    locked = read("catalog.json")
    require(locked["sources"] == pins(), "sources changed")
    return locked["streams"][f"{stage}-{k}-{seed}"]


def replay():
    count = 0
    with n.compiled() as (_, runners, _):
        for stage in STAGES:
            for seed in SEEDS:
                for k in m.CAPS:
                    locked = references(stage, seed, k)
                    for case, ref in zip(inputs(stage, seed), locked, strict=True):
                        observed(case, k, runners["chain"], ref)
                        count += len(METHODS)
    print(f"Verified {count} ordered call and answer streams.")


def verify(data):
    stage, size = data["stage"].split("-")
    seed, k = data["seed"], int(size)
    require(stage in STAGES and seed in SEEDS and k in m.CAPS and str(k) == size, "stage")
    require(data["methods"] == list(METHODS) and data["sources"] == pins(), "methods")
    require(data["sha256"] == m.signature(data), "recording digest")
    require(data["implementation"] == "CPython" and data["hash_seed"] == m.HASH_SEED, "runtime")
    require(module("S/audit").verify(data) is True, "timing audit")
    require(m.load("S/audit.py").verify(data) is True, "parent audit")
    rng = Random(seed)
    records = references(stage, seed, k)
    for item, ref in zip(data["cases"], records, strict=True):
        require({a: b for a, b in item.items() if a != "rounds"} == ref, "reference mismatch")
        orders = [trial["order"] for trial in item["rounds"]]
        require(orders == [row for timed, row in m.blocked_orders(METHODS, rng) if timed],
                "timing order")
        m.check_balance(orders, METHODS)


def measure(stage, k, seed, chain):
    require(os.environ.get("PYTHONHASHSEED") == m.HASH_SEED and not sys.flags.ignore_environment,
            "set PYTHONHASHSEED=280173 before starting Python")
    rng = Random(seed)
    locked = references(stage, seed, k)
    rows = [observed(case, k, chain, ref, rng)
            for case, ref in zip(inputs(stage, seed), locked, strict=True)]
    data = dict(stage=f"{stage}-{k}", seed=seed, methods=list(METHODS), hash_seed=m.HASH_SEED,
                python=platform.python_version(), implementation=platform.python_implementation(),
                machine=platform.machine(), os=platform.system(), sources=pins(), cases=rows)
    data["sha256"] = m.signature(data)
    verify(data)
    return data


def series(folder):
    tag, = [key for key, version in t.VERSIONS.items() if version == platform.python_version()]
    folder.mkdir(parents=True, exist_ok=True)
    with n.compiled() as (_, runners, _):
        for stage in STAGES:
            for k in m.CAPS:
                for seed in SEEDS:
                    dest = folder / f"{stage}-{k}-{tag}-{seed}.json"
                    print(dest.name, flush=True)
                    data = measure(stage, k, seed, runners["chain"])
                    with dest.open("x", encoding="utf-8") as f:
                        f.write(n.save(data) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--catalog", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument("--replay", action="store_true")
    group.add_argument("--stage", choices=STAGES)
    group.add_argument("--series", type=Path)
    group.add_argument("--verify", type=Path)
    parser.add_argument("--capacity", type=int, choices=m.CAPS, default=16)
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    if args.catalog:
        print(json.dumps(catalog(), sort_keys=True, indent=2))
    elif args.check:
        require(catalog() == read("catalog.json"), "changed catalog")
        print("Confirmed input fingerprints and work bounds.")
    elif args.replay:
        replay()
    elif args.verify:
        verify(read(args.verify.resolve()))
        print("Verified recording.")
    elif args.series:
        series(args.series)
    else:
        with n.compiled() as (_, runners, _):
            result = measure(args.stage, args.capacity, SEEDS[int(args.repeat)], runners["chain"])
            print(n.save(result))
