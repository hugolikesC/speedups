"""Time direct, eager and online range sums, including setup in every trial."""

import argparse
from itertools import accumulate
import json
import platform
from random import Random
from statistics import median
from time import perf_counter_ns

from examples import range_sums


def workloads(n, count, seed):
    rng = Random(seed)
    values = tuple(rng.randrange(-1000, 1001) for _ in range(n))

    def window(size):
        start = rng.randrange(n - size + 1)
        return start, start + size

    narrow = [window(rng.randrange(9)) for _ in range(count)]
    wide = [window(rng.randint(n // 4, 3 * n // 4)) for _ in range(count)]
    mixed = [b if i % 5 == 4 else a for i, (a, b) in enumerate(zip(narrow, wide))]
    return values, (
        ("one", [(0, n)]),
        ("at_threshold", [(0, n), (0, 2)]),
        ("narrow", narrow),
        ("mixed", mixed),
        ("wide", wide),
    )


def direct(values, windows):
    return [sum(values[a:b]) for a, b in windows]


def eager(values, windows):
    prefix = list(accumulate(values, initial=0))
    return [prefix[b] - prefix[a] for a, b in windows]


def online(values, windows):
    engine = range_sums(values)
    return [engine.query(q) for q in windows]


def measure(methods, reference, rounds, rng):
    order = list(methods)
    elapsed = {route: [] for route in order}
    for iteration in range(rounds + 1):
        rng.shuffle(order)
        for route in order:
            method = methods[route]
            start = perf_counter_ns()
            result = method()
            ns = perf_counter_ns() - start
            if result != reference:
                raise AssertionError(f"Incorrect result from {route}")
            if iteration:
                elapsed[route].append(ns)
            del result
    return dict(trials_ns=elapsed,
                median_us={key: median(times) / 1000 for key, times in elapsed.items()})


def sample(values, name, windows, rounds, rng):
    methods = {method.__name__: lambda f=method: f(values, windows)
               for method in (direct, eager, online)}
    reference = direct(values, windows)
    simulated = range_sums(values)
    outputs = [simulated.query(q) for q in windows]
    if outputs != reference:
        raise AssertionError("Tracing changed the answers")
    return dict(case=name, arithmetic=simulated.costs._asdict(),
                **measure(methods, reference, rounds, rng))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--size", type=int)
    parser.add_argument("--count", type=int)
    parser.add_argument("--rounds", type=int)
    parser.add_argument("--seed", type=int, default=29618)
    args = parser.parse_args()
    size = (2048 if args.quick else 8192) if args.size is None else args.size
    count = (64 if args.quick else 256) if args.count is None else args.count
    rounds = (3 if args.quick else 7) if args.rounds is None else args.rounds
    if size < 8 or count < 1 or rounds < 1:
        parser.error("Use at least eight samples, one request and one round")
    values, cases = workloads(size, count, args.seed)
    rng = Random(args.seed + 1)
    rows = [sample(values, name, windows, rounds, rng) for name, windows in cases]
    report = dict(runtime=platform.python_implementation(), python=platform.python_version(),
                  os=platform.system(), architecture=platform.machine(),
                  seed=args.seed, size=size, count=count, rounds=rounds, cases=rows)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{size} samples and {count} requests in each long stream. "
              f"Median microseconds over {rounds} rounds, including setup.")
        print("case             built at     us direct    us eager   us online   count optimum   count online")
        for row in rows:
            c, t = row["arithmetic"], row["median_us"]
            print(f"{row['case']:15} {str(c['built_at'] or '-'):>9} "
                  f"{t['direct']:13.1f} {t['eager']:11.1f} {t['online']:11.1f} "
                  f"{c['optimum']:15} {c['online']:14}")


if __name__ == "__main__":
    main()
