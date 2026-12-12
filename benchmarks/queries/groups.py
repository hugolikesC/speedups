"""Compare global choices across data snapshots with unknown future reuse."""

import argparse
import json
import platform
from random import Random

from bench import direct, eager, measure, online
from examples import range_sums


def snapshots(size, length, count, rng):
    items = []
    for _ in range(count):
        values = tuple(rng.randrange(-1000, 1001) for _ in range(size))
        windows = [(0, size)]
        for _ in range(length - 1):
            width = rng.randint(size // 4, 3 * size // 4)
            a = rng.randrange(size - width + 1)
            windows.append((a, a + width))
        items.append((values, windows))
    return items


def known_length(values, windows):
    # Information only available to a caller who already has the entire batch.
    method = direct if len(windows) == 1 else eager
    return method(values, windows)


def experiment(items, long_ids, rounds, rng):
    groups = [(values, windows if i in long_ids else windows[:1])
              for i, (values, windows) in enumerate(items)]
    methods = {method.__name__: lambda f=method: [f(v, w) for v, w in groups]
               for method in (direct, eager, online, known_length)}
    reference = methods["direct"]()
    totals = dict(direct=0, eager=0, online=0, optimum=0)
    for (values, windows), expected in zip(groups, reference):
        engine = range_sums(values)
        if [engine.query(q) for q in windows] != expected:
            raise AssertionError("Online output changed under observation")
        costs = engine.costs
        if costs.optimum != (costs.direct if len(windows) == 1 else costs.eager):
            raise AssertionError("Known-length comparison has the wrong quoted cost")
        for key in totals:
            totals[key] += getattr(costs, key)
    return dict(long=len(long_ids), arithmetic=totals,
                **measure(methods, reference, rounds, rng))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=8192)
    parser.add_argument("--length", type=int, default=256)
    parser.add_argument("--snapshots", type=int, default=8)
    parser.add_argument("--rounds", type=int, default=7)
    parser.add_argument("--seed", type=int, default=61311)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.size < 8 or args.length < 2 or args.snapshots < 1 or args.rounds < 1:
        parser.error("Need size >= 8, length >= 2, positive snapshots and rounds")
    rng = Random(args.seed)
    items = snapshots(args.size, args.length, args.snapshots, rng)
    order = list(range(len(items)))
    rng.shuffle(order)
    sizes = sorted({0, 1, len(items) // 4, len(items) // 2,
                    (3 * len(items)) // 4, len(items)})
    rows = [experiment(items, set(order[:size]), args.rounds, rng) for size in sizes]
    if args.json:
        print(json.dumps(dict(config=vars(args), python=platform.python_version(),
                              runtime=platform.python_implementation(), os=platform.system(),
                              architecture=platform.machine(), cases=rows), indent=2))
    else:
        print(f"{len(items)} independent snapshots of {args.size} elements, "
              f"median microseconds over {args.rounds} rounds, including setup.")
        print(f"Each has one full-width request. Long streams have {args.length} requests total.")
        print("long   direct      eager     online   known length")
        for row in rows:
            t = row["median_us"]
            print(f"{row['long']:4d} {t['direct']:9.1f} {t['eager']:10.1f} "
                  f"{t['online']:10.1f} {t['known_length']:14.1f}")


if __name__ == "__main__":
    main()
