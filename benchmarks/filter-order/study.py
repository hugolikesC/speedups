"""Balanced filter comparison. Times are integer nanoseconds for a complete call."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from math import prod
import os
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

from controls import FIXED, pilot
from contract import audit, require, same, screen
from QA.extra import audit as challenge


BASE = Path(__file__).resolve().parent
PLAN = json.loads((BASE / "plan.json").read_bytes())
SPLITS = {"selection": PLAN["selection"], "final": PLAN["final"], "source": "s"}


def read(name):
    return json.loads((BASE / name).read_bytes())


def digest(name):
    return sha256((BASE / name).read_bytes()).hexdigest()


def files(split):
    fixed = read("implementations.json")
    paths = {**PLAN["sources"], **fixed}
    if split:
        paths["eligibility.json"] = digest("eligibility.json")
    if split in ("selection", "final"):
        for k in SPLITS[split]:
            paths[k + "/cases.py"] = PLAN["workloads"][k]
    for path, code in paths.items():
        require(digest(path) == code, "source changed " + path)
    return paths


def module(name):
    key = "filters_" + name.replace("/", "_").replace(".", "_")
    spec = spec_from_file_location(key, BASE / name)
    mod = module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def entries():
    yield from FIXED.items()
    yield "pilot", pilot
    for k in PLAN["entry_points"]:
        yield k, module(k + "/order.py").run


def eligibility():
    pinned = files(None)
    passed, failed = {}, {}
    for k, fn in entries():
        try:
            passed[k] = {"positions": screen(fn), "aliases": challenge(fn)}
        except Exception as exc:
            if k in FIXED or k == "pilot":
                raise
            failed[k] = type(exc).__name__ + ": " + str(exc)
    return {"passed": passed, "failed": failed, "python": platform.python_version(),
            "sources": pinned}


def orders(names, rng):
    for _ in range(PLAN["warmups"]):
        random_order = list(names)
        rng.shuffle(random_order)
        yield False, random_order
    for _ in range(PLAN["cycles"]):
        cycle = list(names)
        rng.shuffle(cycle)
        offsets = list(range(len(cycle)))
        rng.shuffle(offsets)
        for i in offsets:
            yield True, cycle[i:] + cycle[:i]


def measure(case, methods, rng):
    name, tests, rows = case
    require(type(tests) is tuple and len(tests) == 3, "test signature")
    require(type(rows) is list and rows, "empty or invalid row list")
    original = list(rows)
    reference = FIXED["123"](tests, rows)
    calls = {k: audit(fn, tests, rows) for k, fn in methods.items()}
    rounds = []
    for timed, order in orders(methods, rng):
        ns = {}
        for k in order:
            run = methods[k]
            start = perf_counter_ns()
            result = run(tests, rows)
            elapsed = perf_counter_ns() - start
            require(same(rows, original), name + " mutated input " + k)
            require(same(result, reference), name + " incorrect answer " + k)
            require(elapsed > 0, "clock resolution")
            del result
            ns[k] = elapsed
        if timed:
            rounds.append({"order": order, "ns": ns})
    return {"name": name, "size": len(rows), "matches": len(reference),
            "audit_calls": calls, "rounds": rounds}


def midpoint(trials):
    """Twice the median to preserve half nanoseconds exactly."""
    xs = sorted(trials)
    return xs[len(xs) // 2] + xs[(len(xs) - 1) // 2]


def decision(cases, names):
    # Numerators are common across methods. Minimize the exact denominator.
    def score(k):
        total = prod(midpoint(r["ns"][k] for r in c["rounds"]) for c in cases)
        return total, k
    return min((k for k in names if k not in FIXED), key=score)


def choice():
    record = read("selected.json")
    require(record["selection_sha256"] == digest("selection.json"), "selection digest")
    data = read("selection.json")
    require(data["split"] == "selection" and data["seed"] == PLAN["seeds"][0],
            "wrong selection")
    require(record["choice"] == verify(data), "incorrect choice")
    return record["choice"]


def verify(data):
    split = data["split"]
    require(split in SPLITS and data["seed"] in PLAN["seeds"], "split or seed")
    require(data["sources"] == files(split), "implementation hashes")
    require(data["hash_seed"] == PLAN["hash_seed"], "hash seed")
    names = list(read("eligibility.json")["passed"])
    require(data["methods"] == names, "unexpected methods")
    require(data["choice"] == (None if split == "selection" else choice()), "selection")
    cases = data["cases"]
    require(len(cases) == len(SPLITS[split]) * 3, "wrong case count")
    require(len({c["name"] for c in cases}) == len(cases), "duplicate case")
    rng = Random(data["seed"])
    for i, case in enumerate(cases):
        require(case["name"].startswith(SPLITS[split][i // 3].lower() + "-"), "case order")
        n, m = case["size"], case["matches"]
        require(type(n) is int and type(m) is int and n > 0 and 0 <= m <= n, "row count")
        require(set(case["audit_calls"]) == set(names), "audit methods")
        for k, counts in case["audit_calls"].items():
            require(len(counts) == 3 and all(type(t) is int and m <= t <= n for t in counts),
                    "per-predicate work")
            require(n + 2*m <= sum(counts) <= 3*n, "total work")
            if k in FIXED:
                a, b, c = [counts[int(v)-1] for v in k]
                require(a == n and a >= b >= c, "fixed filter counts")
        planned = [seq for timed, seq in orders(names, rng) if timed]
        require(planned == [r["order"] for r in case["rounds"]], "order imbalance")
        for row in case["rounds"]:
            require(set(row["ns"]) == set(names), "missing methods")
            require(all(type(x) is int and x > 0 for x in row["ns"].values()), "time")
    top = decision(cases, names)
    require(data["top"] == top, "selection mismatch")
    return top


def benchmark(split, repeat):
    seed = PLAN["seeds"][repeat]
    require(os.environ.get("PYTHONHASHSEED") == PLAN["hash_seed"], "set PYTHONHASHSEED=280173")
    chosen = None if split == "selection" else choice()
    sources = files(split)
    eligible = read("eligibility.json")
    require(eligible["sources"] == files(None), "wrong eligibility check")
    methods = {k: fn for k, fn in entries() if k in eligible["passed"]}
    rng = Random(seed)
    cases = []
    for k in SPLITS[split]:
        source = "source.py" if k == "s" else k + "/cases.py"
        group = list(module(source).cases(seed))
        require(len(group) == 3, "family must have three requests")
        for case in group:
            print(case[0], file=sys.stderr, flush=True)
            cases.append(measure(case, methods, rng))
    data = {"python": platform.python_version(), "os": platform.system(),
            "machine": platform.machine(), "methods": list(methods),
            "split": split, "seed": seed, "hash_seed": PLAN["hash_seed"],
            "cases": cases, "sources": sources, "choice": chosen,
            "top": decision(cases, methods)}
    verify(data)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    target = p.add_mutually_exclusive_group(required=True)
    target.add_argument("--eligibility", action="store_true")
    target.add_argument("--split", choices=list(SPLITS))
    target.add_argument("--verify", type=Path)
    p.add_argument("--repeat", action="store_true")
    args = p.parse_args()
    if args.verify:
        data = json.loads(args.verify.read_bytes())
        print("Verified", data["split"], data["seed"], "best automatic score", verify(data))
        return
    result = eligibility() if args.eligibility else benchmark(args.split, int(args.repeat))
    print(json.dumps(result, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
