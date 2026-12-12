"""Validate and measure separate exact calls. Inputs and checks are untimed."""
import argparse
from functools import partial
import json
from random import Random
from statistics import median
import sys
from time import process_time_ns

import certificates as c
from workloads import batches


WIDE = 1073741789


def fixed_witness(a, *, p=c._P, lifts=0):
    direct = c._direct_matrix(a)
    if direct is not None:
        return direct
    result = c._witness(a, p, lifts)
    return c.nonsingular_exact(a) if result is None else result


def sized(terms, sample):
    if not terms:
        return 0
    width = terms[len(terms)//2][1].bit_length() if sample else max(
        b.bit_length() for _,b in terms)
    return c.floor_fixed(terms, bits=min(256, width+1))


METHODS = {
    "matrix": {
        "full": c.nonsingular_exact,
        "one": c.nonsingular_fixed,
        "two": partial(c.nonsingular_fixed, second=True),
        "witness": fixed_witness,
        "fermat": partial(fixed_witness, p=65537),
        "wide": partial(fixed_witness, p=WIDE),
        "lift": partial(fixed_witness, lifts=1),
        "wide-lift": partial(fixed_witness, p=WIDE, lifts=1),
        "probe": c.nonsingular,
    },
    "total": {
        "full": c.floor_exact,
        **{str(k): partial(c.floor_fixed, bits=k) for k in (12, 64, 128, 256)},
        "sample": partial(sized, sample=True),
        "maximum": partial(sized, sample=False),
        "probe": c.floor_total,
    },
}


def coverage(task, data):
    if task == "matrix":
        active = [a for a in data if len(a) >= c._MIN_ORDER and c._direct_matrix(a) is None]

        def count(steps):
            return sum(c._witness(a, c._P, steps) is not None for a in active)

        first = count(0)
        total = count(2)
        third = total-count(1)
    else:
        active = [t for t in data if c._direct_total(t) is None]
        first = sum(c._interval(t, 12+(len(t)-1).bit_length()) is not None for t in active)
        total = sum(c.floor_probe(x) is not None for x in active)
        third = 0
    return {"first": first, "second": total-first-third, "third": third,
            "fallback": len(active)-total, "direct": len(data)-len(active)}


def measure(task, case, pairs, rounds, rng):
    methods = METHODS[task]
    names = list(methods)
    data, answers = zip(*pairs)
    samples = {key: [] for key in methods}
    repeat = 64 if case in ("small", "zero-column", "triangular", "common") else 1
    for name, method in methods.items():
        for x, y in pairs:
            v = method(x)
            if type(v) is not type(y) or v != y:
                raise AssertionError((task, case, name))
    for _ in range(rounds):
        rng.shuffle(names)
        for name in names:
            method = methods[name]
            start = process_time_ns()
            for _ in range(repeat):
                actual = tuple(map(method, data))
            samples[name].append(process_time_ns()-start)
            if actual != answers:
                raise AssertionError((task, case, name))
    calls = len(data)*repeat
    med = {name: median(values)/(calls*1000) for name,values in samples.items()}
    best = min((k for k in methods if k not in ("full", "probe")), key=med.get)
    return {"task":task, "case":case, "inputs":len(data), "calls_per_round":calls,
            "coverage":coverage(task,data), "elapsed_ns":samples, "median_us":med,
            "best_fixed":best, "vs_full":med["full"]/med["probe"],
            "vs_fixed":med[best]/med["probe"]}


def run(seed, rounds):
    if rounds < 1:
        raise ValueError("rounds must be positive")
    groups = batches(seed)
    rng = Random(seed+1)
    rows = [measure(task, case, pairs, rounds, rng) for task, group in groups.items()
            for case, pairs in group.items()]
    return {"seed": seed, "rounds": rounds, "clock": "process_time_ns",
            "python": sys.implementation.name, "version": sys.version.split()[0],
            "platform": sys.platform, "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=980731)
    parser.add_argument("--rounds", type=int, default=7)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = run(args.seed, args.rounds)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("Median CPU microseconds per request. Speed ratios above 1 favor the probe.")
        print("task    case               hits direct      full  best fixed      us      probe    full/x  fixed/x")
        for r in result["rows"]:
            n, m, b = r["inputs"], r["median_us"], r["best_fixed"]
            hits = sum(r["coverage"][k] for k in ("first", "second", "third"))
            print(f"{r['task']:7} {r['case']:15} {hits:3}/{n:<3} {r['coverage']['direct']:6} {m['full']:9.2f} "
                  f"{b:>10} {m[b]:8.2f} {m['probe']:9.2f} {r['vs_full']:8.2f} {r['vs_fixed']:8.2f}")
