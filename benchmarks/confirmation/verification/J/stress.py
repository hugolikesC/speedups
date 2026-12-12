"""Targeted post-selection tests for the ordered pure-batch policies."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from math import isqrt
from operator import itemgetter
import os
from pathlib import Path
from random import Random
from runpy import run_path
from statistics import median
import sys
from time import perf_counter_ns


SOURCES = {
    "direct": "universal/baselines.py",
    "tight": "confirmation/R/controls.py",
    "K": "confirmation/K/candidate.py",
    "E": "universal/E/candidate.py",
    "T": "confirmation/T/candidate.py",
}
LOCKED = {
    "direct": "c74d8d5d29bd249e64688ebdf17821b60470aa234ab365f4f64378985798ea37",
    "tight": "ed3477b3ec495497d3cc341640487017c81540af62a104107552fe47444364cd",
    "K": "9f20ce93d3b2f0a3183d5c3b0fda954ca3ba31385d399e98fec6bb25189f9b50",
    "E": "15f2aae79e468859de9c4d7a1b07442b1d87c5b3e98d51627c305ac876525b83",
    "T": "e3cbd7d7f33792fa4e792d319e3d426b438dc505758b66712d748e8ec0eead6d",
}
OLD = ("period_257", "cheap_unique", "wide_64", "all_collide", "isolated_plain",
       "isolated_third", "valid_first", "valid_last", "visible_width", "hidden_width")
MOD = sys.hash_info.modulus
BASE = MOD << 512


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def identity(record):
    return record


def image_ids(seed):
    # Eight copies of one snapshot. Consecutive sweeps use different copies.
    raw = Random(seed).randbytes(512 * 1024)
    copies = [memoryview(raw).tobytes() for _ in range(8)]
    return [(copies[(i // 32) % 8], i % 32) for i in range(512)]


def late_squares():
    # The square roots are BASE+i throughout. Only the suffix shares a hash.
    return [(BASE + i)**2 if i <= 160 else BASE * (BASE + 2*i) + MOD
            for i in range(1, 641)]


def load(root, seed):
    bench = root / "benchmarks"
    sys.path[:0] = [str(bench / "map-stress"), str(root)]
    paths = [*SOURCES.values(), "balance.py", "map-stress/followup.py", "map-stress/workloads.py"]
    digests = {rel: sha256((bench / rel).read_bytes()).hexdigest() for rel in paths}
    for name, digest in LOCKED.items():
        require(digests[SOURCES[name]] == digest, f"{name} source differs from the locked version")
    methods = {name: run_path(str(bench / rel))[name if name in ("direct", "tight") else "run"]
               for name, rel in SOURCES.items()}
    old = run_path(str(bench / "map-stress/followup.py"))
    cases = {c.name: c for c in (*old["cases"](seed), *old["additions"]())}
    case = old["Case"]
    work = [cases[name] for name in OLD]
    work.append(cases["hidden_width"]._replace(name="projected_hidden", key=identity))
    work.append(case("image_ids", itemgetter(1), lambda: image_ids(seed)))
    work.append(case("late_squares", isqrt, late_squares))
    return methods, work, digests


def validate(name, out, count, expected, distinct):
    require(type(out) is list and out == expected and
            all(type(x) is type(y) for x, y in zip(out, expected)), f"{name} answers")
    require(type(count) is int and distinct <= count <= len(expected), f"{name} count")
    if name in ("direct", "tight"):
        require(count == len(expected), f"{name} skipped a call")


def audit(case, methods):
    # Only these independent, untimed builds are inspected or hashed.
    ref = case.make()
    expected = list(map(case.fn, ref))
    first = {}
    for i, row in enumerate(ref):
        first.setdefault(row if case.key is None else case.key(row), i)
    groups = Counter(map(hash, first))
    largest = max(groups.values())
    if case.name == "image_ids":
        require(expected == list(range(32))*16 and len(first) == 32 and largest == 1,
                "snapshot keys or label collisions")
        require(all(len(x) == 524288 for x, _ in ref) and len({id(x) for x, _ in ref}) == 8 and
                all(x[0] is not y[0] for x, y in zip(ref, ref[32:])), "snapshot identities")
    if case.name == "late_squares":
        require(expected == list(range(BASE + 1, BASE + 641)), "integer square roots")
        require(len(first) == 640 and largest == groups[0] == 480 and len(groups) == 161,
                "integer collision profile")
    if case.name == "projected_hidden":
        require(len(ref) == 121 and all(case.key(x) is x for x in ref) and
                len(first) == 95 and sum(len(x) == 131072 for x in ref) == 94,
                "unexpected byte-record counts")

    required = set(first.values())
    observed = {}
    for name, run in methods.items():
        items = case.make()
        original = items[:]
        if case.name == "image_ids":
            require({id(row[0]) for row in ref}.isdisjoint(id(row[0]) for row in items),
                    "reused snapshot storage")
        if type(ref[0]) is bytes:
            require(all(x is not y for x, y in zip(ref, items)), "reused byte records")
        calls = []

        def tracked(x):
            calls.append(x)
            return case.fn(x)

        out, count = run(tracked, items, case.key)
        validate(name, out, count, expected, len(first))
        require(items == ref and all(x is y for x, y in zip(items, original)), "input mutation")
        pos = 0
        for i, row in enumerate(original):
            if pos < len(calls) and calls[pos] is row:
                pos += 1
            else:
                require(i not in required, f"{name} skipped representative {i}")
        require(pos == count == len(calls), f"{name} call sequence")
        observed[name] = count
        del items, original, calls, out
    return expected, {"n": len(ref), "objects": len(set(map(id, ref))),
                      "distinct": len(first), "max_hash_group": largest,
                      "collision_pairs": sum(n*(n-1)//2 for n in groups.values()),
                      "audit_calls": observed}


def measure(case, methods, expected, info, schedule):
    trials = {m: {"ns": [], "calls": []} for m in methods}
    fn, key = case.fn, case.key
    for record, names in schedule:
        for name in names:
            run, items = methods[name], case.make()
            start = perf_counter_ns()
            out, count = run(fn, items, key)
            ns = perf_counter_ns() - start
            validate(name, out, count, expected, info["distinct"])
            if record:
                trials[name]["ns"].append(ns)
                trials[name]["calls"].append(count)
            del out, items
    info["warmup"] = [names for record, names in schedule if not record]
    info["order"] = [names for record, names in schedule if record]
    info["methods"] = trials


def experiment(args, balance):
    methods, cases, digests = load(args.root, args.seed)
    rng = Random(args.seed)
    report = {"python": sys.version.split()[0], "runtime": sys.implementation.name,
              "platform": sys.platform, "hash_seed": os.environ.get("PYTHONHASHSEED"),
              "modulus": MOD, "seed": args.seed, "clock": "perf_counter_ns",
              "sources": digests, "script": sha256(Path(__file__).read_bytes()).hexdigest(),
              "cases": {}}
    for case in cases:
        expected, info = audit(case, methods)
        if not args.check_only:
            schedule = list(balance["blocked_orders"](methods, rng))
            measure(case, methods, expected, info, schedule)
            balance["check_balance"](info["order"], methods)
        report["cases"][case.name] = info
    return report


def show(report, balance):
    require(all(report["sources"][SOURCES[m]] == h for m, h in LOCKED.items()), "method digest")
    print(len(report["cases"]), "audited batches on", report["runtime"], report["python"])
    if "methods" not in next(iter(report["cases"].values())):
        return
    print("Median microseconds. K/loop above 1 means slower than the faster direct loop.")
    print(f"{'case':18} {'n':>5} {'keys':>5} {'hash':>5}" +
          "".join(f"{name:>10}" for name in SOURCES) + f"{'K/loop':>9} {'K calls':>11}")
    for label, case in report["cases"].items():
        balance["check_balance"](case["order"], SOURCES)
        require(len(case["warmup"]) == 2 and
                all(sorted(order) == sorted(SOURCES) for order in case["warmup"]), "warmups")
        stats = case["methods"]
        for name in SOURCES:
            s = stats[name]
            require(len(s["ns"]) == len(s["calls"]) == len(case["order"]), "sample count")
            lower = case["n"] if name in ("direct", "tight") else case["distinct"]
            require(all(type(t) is int and t > 0 for t in s["ns"]), "invalid duration")
            require(all(type(n) is int and lower <= n <= case["n"] for n in s["calls"]),
                    "invalid evaluation count")
        us = {name: median(stats[name]["ns"])/1000 for name in SOURCES}
        ratio = us["K"] / min(us["direct"], us["tight"])
        samples = stats["K"]["calls"]
        calls = str(min(samples)) if min(samples) == max(samples) else f"{min(samples)}..{max(samples)}"
        print(f"{label:18} {case['n']:5} {case['distinct']:5} {case['max_hash_group']:5}" +
              "".join(f"{v:10.2f}" for v in us.values()) + f"{ratio:9.2f} {calls:>11}")


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, help="Repository root if running outside the source tree")
    p.add_argument("--seed", type=int, default=42613)
    p.add_argument("--json", action="store_true")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check-only", action="store_true")
    mode.add_argument("--report", type=Path)
    args = p.parse_args()
    if args.report and args.json:
        p.error("--report reads saved data and cannot be used with --json")
    args.root = args.root.resolve() if args.root else Path(__file__).resolve().parents[4]
    balance = run_path(str(args.root / "benchmarks/balance.py"))
    report = json.loads(args.report.read_bytes()) if args.report else experiment(args, balance)
    if args.json:
        print(json.dumps(report, separators=(",", ":"), allow_nan=False))
    else:
        show(report, balance)


if __name__ == "__main__":
    main()
