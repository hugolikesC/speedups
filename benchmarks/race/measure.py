"""Compare fixed methods and cyclic shares on independent single requests."""
from __future__ import annotations

import argparse
from functools import partial
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

from check import checks, drain, same
from fixtures import cases

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from speedups import race


def ordinary(fn):
    return fn(), None


def run(factories, first_weight):
    weights = {next(iter(factories)): first_weight}
    outcome = race(factories, weights=weights)
    return outcome.value, outcome.counts


def experiment(name, direct, factories, trials, rng):
    left, right = factories
    methods = {"direct": partial(ordinary, direct),
               left: partial(drain, factories[left]),
               right: partial(drain, factories[right]),
               "equal": partial(run, factories, 1),
               "favor_first": partial(run, factories, 9)}
    expected = direct()
    counts = {m: task()[1] for m, task in methods.items()}
    for method, w in (("equal", 1), ("favor_first", 9)):
        a, b = counts[left], counts[right]
        # In the absence of competition the first method would finish at
        # a + floor((a-1) / w). The second would finish at b*(w+1).
        predicted = min(a + (a - 1) // w, b * (w + 1))
        same(sum(n for _, n in counts[method]), predicted)
    rounds = []
    for i in range(trials + 2):
        order = list(methods)
        rng.shuffle(order)
        times = {}
        for method in order:
            task = methods[method]
            start = perf_counter_ns()
            answer, work = task()
            elapsed = perf_counter_ns() - start
            same(answer, expected)
            same(work, counts[method])
            times[method] = elapsed
        if i >= 2:
            rounds.append({"order": order, "ns": times})
    ns = {k: median(r["ns"][k] for r in rounds) for k in methods}
    return {"case": name, "answer": expected, "methods": [left, right],
            "steps": counts, "median_ns": ns, "rounds": rounds}


def display(data):
    print("Case | Plain | First | Second | Equal | 9 to 1 | Plain / equal")
    print("---|---:|---:|---:|---:|---:|---:")
    for row in data["cases"]:
        ns = row["median_ns"]
        labels = ["direct", *row["methods"], "equal", "favor_first"]
        print(" | ".join([row["case"], *[f"{ns[m]/1000:,.2f}" for m in labels],
                          f'{ns["direct"]/ns["equal"]:.2f}×']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=11)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.report:
        display(json.loads(args.report.read_bytes()))
        return
    if args.trials < 1:
        parser.error("trials must be positive")
    checks()
    rng = Random(931117)
    results = [experiment(*case, args.trials, rng) for case in cases()]
    print(json.dumps({"python": platform.python_version(), "os": platform.system(),
                      "machine": platform.machine(), "trials": args.trials,
                      "cases": results}, allow_nan=False))


if __name__ == "__main__":
    main()
