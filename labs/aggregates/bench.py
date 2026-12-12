"""Measure exact aggregate setup, patching and answer checks in one process."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import platform
from random import Random
from statistics import median
from time import perf_counter_ns as clock

from controls import methods
from operations import OPERATIONS
from workloads import CASES, fixture, verified_answers


def measure(op, case, n, trials, rng, smoke):
    data, batches = fixture(op, case, n, smoke=smoke)
    t0 = clock()
    expected = verified_answers(op, data, batches)
    oracle_ns = clock() - t0
    runners = methods(op)
    names = list(runners)
    phases = ("setup", "updates", "total", "verification", "verified_total")
    times = {name: {key: [] for key in phases} for name in names}
    for trial in range(trials + 1):
        rng.shuffle(names)
        for name in names:
            store = answers = None
            t0 = clock()
            store = runners[name](data)
            answers = [store.value]
            t1 = clock()
            for batch in batches:
                answers.append(store.apply(batch))
            t2 = clock()
            if answers != expected or store.value != expected[-1]:
                raise AssertionError((op.name, case, name, trial))
            t3 = clock()
            if trial:
                for key, elapsed in zip(phases, (t1-t0, t2-t1, t2-t0, t3-t2, t3-t0)):
                    times[name][key].append(elapsed)

    # Count operations in a separate untimed pass.
    counts = {}
    for name in ("dirty_tree", "adaptive", "blocked"):
        store = runners[name](data)
        choices, merges, scanned = Counter(), 0, 0
        for batch in batches:
            store.apply(batch)
            choices[store.last.strategy] += 1
            merges += store.last.merges
            if name == "blocked":
                scanned += store.last.records_scanned
        counts[name] = {"merges": merges, "strategies": dict(choices)}
        if name == "blocked":
            counts[name]["records_scanned"] = scanned
    med = {name: {key: median(row) for key, row in phase.items()}
           for name, phase in times.items()}
    ratios = {}
    for phase in ("updates", "total", "verified_total"):
        others = [name for name in names if name not in ("adaptive", "blocked")]
        best = min(others, key=lambda name: med[name][phase])
        ratios[phase] = {
            "best_control": best,
            "best_over_adaptive": round(med[best][phase]/med["adaptive"][phase], 4),
            "best_over_blocked": round(med[best][phase]/med["blocked"][phase], 4),
            **{f"all_over_{candidate}": {
                name: round(med[name][phase]/med[candidate][phase], 4)
                for name in sorted(others)}
               for candidate in ("adaptive", "blocked")},
        }
    return {
        "operation": op.name, "workload": case, "batches": len(batches),
        "assignments": sum(len(b) for b in batches),
        "distinct_assignments": sum(len(dict(b)) for b in batches),
        "answers_sha256": sha256(json.dumps(expected).encode()).hexdigest(),
        "counts": counts, "independent_oracle_ns": oracle_ns,
        "median_ms": {name: {k: round(v/1e6, 6) for k, v in row.items()}
                      for name, row in med.items()},
        "ratios": ratios, "samples_ns": times,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--n", type=int)
    p.add_argument("--trials", type=int)
    p.add_argument("--smoke", action="store_true", help="quick small-input checks")
    args = p.parse_args()
    n = args.n if args.n is not None else (257 if args.smoke else 8192)
    trials = args.trials if args.trials is not None else (1 if args.smoke else 5)
    if n < 64 or trials < 1:
        p.error("use at least 64 records and one trial")
    rng = Random(14024)
    report = {
        "implementation": platform.python_implementation(),
        "python": platform.python_version(), "system": platform.system(),
        "machine": platform.machine(), "n": n, "trials": trials,
        "smoke": args.smoke, "workload_seed": 36191, "order_seed": 14024,
        "results": [measure(op, case, n, trials, rng, args.smoke)
                    for op in OPERATIONS for case in CASES],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
