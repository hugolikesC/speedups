"""Post-selection stress tests with fresh inputs and balanced method order."""

import argparse
import gc
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns
import tracemalloc

from runners import METHODS, digests, reference, validate
from workloads import QUICK, cases


def rotation(rng):
    # Successive offsets cover all five nonzero residues modulo six.
    names = list(METHODS)
    rng.shuffle(names)
    rows = [[names[(i + k) % 6] for k in (0, 1, 5, 2, 4, 3)] for i in range(6)]
    rng.shuffle(rows)
    return rows


def timed(case, cycles, rng):
    expected, distinct = reference(case)
    info = {m: {"ns": [], "calls": []} for m in METHODS}
    warmup = [rng.sample(list(METHODS), 6) for _ in range(2)]
    orders = [row for _ in range(cycles) for row in rotation(rng)]
    for i, row in enumerate(warmup + orders):
        for name in row:
            run = METHODS[name]
            items = case.make()
            start = perf_counter_ns()
            result, calls = run(case.fn, items, case.key)
            ns = perf_counter_ns() - start
            validate(name, result, calls, expected, distinct)
            if i >= len(warmup):
                info[name]["ns"].append(ns)
                info[name]["calls"].append(calls)
            del result, items
    return dict(n=len(expected), distinct=distinct, warmup=warmup, order=orders, methods=info)


def memory(case, stats):
    # A separate pass since tracing perturbs both thresholds and elapsed times.
    expected, distinct = reference(case)
    for name, run in METHODS.items():
        items = case.make()
        gc.collect()
        tracemalloc.start()
        try:
            result, calls = run(case.fn, items, case.key)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        validate(name, result, calls, expected, distinct)
        stats["methods"][name]["traced"] = dict(peak_bytes=peak, calls=calls)
        del result, items


def experiment(args):
    if tracemalloc.is_tracing():
        raise RuntimeError("Disable external allocation tracing for timing")
    rng = Random(args.seed)
    cycles = args.cycles or (1 if args.quick else 2)
    work = [c for c in cases(args.seed) if not args.quick or c.name in QUICK]
    stats = {c.name: timed(c, cycles, rng) for c in work}
    if not args.no_memory:
        for c in work:
            memory(c, stats[c.name])
    return dict(python=platform.python_version(), runtime=platform.python_implementation(),
                os=platform.system(), machine=platform.machine(), candidates=digests(),
                modulus=sys.hash_info.modulus, hash_seed=os.environ.get("PYTHONHASHSEED"),
                seed=args.seed, cycles=cycles, quick=args.quick, cases=stats)


def show(data):
    print(data["runtime"], data["python"], "median milliseconds and median calls")
    print(f"{'case':16} {'n':>6} {'keys':>6}", " ".join(f"{k:>14}" for k in METHODS))
    for name, case in data["cases"].items():
        cols = []
        for method in METHODS:
            m = case["methods"][method]
            cols.append(f"{median(m['ns']) / 1e6:8.3f}/{median(m['calls']):5g}")
        print(f"{name:16} {case['n']:6} {case['distinct']:6}", " ".join(cols))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="Seven cases and one rotation")
    parser.add_argument("--cycles", type=int, help="Complete six-round rotations")
    parser.add_argument("--seed", type=int, default=42613)
    parser.add_argument("--no-memory", action="store_true", help="Skip separate peak checks")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--report", type=Path, help="Summarize previously saved JSON")
    args = parser.parse_args()
    if args.cycles is not None and args.cycles < 1:
        parser.error("Use a positive number of cycles")
    data = json.loads(args.report.read_text()) if args.report else experiment(args)
    if args.json:
        print(json.dumps(data, separators=(",", ":"), allow_nan=False))
    else:
        show(data)
