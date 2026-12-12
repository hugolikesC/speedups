"""Show how the number of wide windows changes the fastest end-to-end method."""
import argparse
import json
import platform
import random
import statistics
import time

from intervals import IntervalIndex, Full, Linear, direct, workload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=7)
    parser.add_argument("--jobs", type=int, default=8192)
    args = parser.parse_args()
    if min(args.jobs, args.trials) <= 0:
        parser.error("use positive job and trial counts")
    trials = args.trials
    rows, windows = workload(args.jobs, 256, "wide")
    correct = [direct(rows, a, b) for a, b in windows]
    rng = random.Random(18330)
    reports = []
    for size in (1, 2, 3, 4, 8, 16, 32, 64, 128, 256):
        queries = windows[:size]
        expected = correct[:size]

        def evaluate(index):
            return [index.query(a, b) for a, b in queries]

        methods = {
            "linear": lambda: evaluate(Linear(rows)),
            "sparse": lambda: evaluate(Full(rows)),
            "blocks": lambda: evaluate(IntervalIndex(rows)),
        }
        if size <= 8:
            methods["direct"] = lambda: [direct(rows, a, b) for a, b in queries]
        times = {name: [] for name in methods}
        order = list(methods)
        for rep in range(trials + 1):
            rng.shuffle(order)
            for name in order:
                result = None
                t0 = time.perf_counter_ns()
                result = methods[name]()
                elapsed = time.perf_counter_ns() - t0
                if result != expected:
                    raise AssertionError((size, name, rep))
                if rep:
                    times[name].append(elapsed)
        reports.append({"queries": size, "samples_ns": times,
                        "median_ms": {k: round(statistics.median(v) / 1e6, 6)
                                      for k, v in times.items()}})
    print(json.dumps({"jobs": args.jobs, "trials": trials, "seed": 8940, "order_seed": 18330,
                      "system": platform.system(), "architecture": platform.machine(),
                      "python": platform.python_version(), "results": reports}, indent=2))


if __name__ == "__main__":
    main()
