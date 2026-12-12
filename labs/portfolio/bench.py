"""Replay the same requests against fixed methods, selectors and hindsight."""

import argparse
from collections import Counter
import json
import platform
from random import Random
from statistics import median
from time import perf_counter_ns as now

if __package__:
    from .cases import CASES
    from .portfolio import Portfolio
else:
    from cases import CASES
    from portfolio import Portfolio

STREAMS = ("small", "large", "phases", "shuffled")


def requests(case, profile, size, seed):
    rng = Random(seed)
    small, large = [False] * (size // 4), [True] * (size // 4)
    if profile == "small":
        flags = small * 4
    elif profile == "large":
        flags = large * 4
    else:
        flags = (small + large) * 2
    records = [case.make(rng, flag) for flag in flags]
    if profile == "shuffled":
        Random(seed + 1).shuffle(records)
    return records


def hindsight(methods, records, expected, passes, rng):
    # Benchmark only. The selector never receives these observations.
    observations = [[] for _ in methods]
    order = list(range(len(methods)))
    for trial in range(passes + 1):
        rng.shuffle(order)
        for i in order:
            fn = methods[i]
            row = []
            for q, reference in zip(records, expected):
                t = now()
                answer = fn(q)
                elapsed = now() - t
                if answer != reference:
                    raise AssertionError("Method outputs differ during hindsight profiling")
                row.append(elapsed)
                del answer
            if trial:
                observations[i].append(row)
    typical = [[median(times) for times in zip(*rows)] for rows in observations]
    return [min(range(len(methods)), key=lambda i: typical[i][j]) for j in range(len(records))]


def trial(case, records, rounds, passes, rng):
    methods, shape = case.methods, case.shape
    expected = [methods[0](q) for q in records]
    plan = hindsight(methods, records, expected, passes, rng)

    def run_online():
        p = Portfolio(methods)
        return [p.run(q) for q in records], p

    def run_keyed():
        p = Portfolio(methods)
        return [p.run(q, key=shape(q)) for q in records], p

    def run_hindsight():
        return [methods[i](q) for i, q in zip(plan, records)], None

    jobs = {fn.__name__: lambda f=fn: ([f(q) for q in records], None) for fn in methods}
    jobs.update(online=run_online, keyed=run_keyed, hindsight=run_hindsight)
    elapsed = {name: [] for name in jobs}
    counts = {"online": [], "keyed": []}
    order = list(jobs)
    for repeat in range(rounds + 1):
        rng.shuffle(order)
        for name in order:
            job = jobs[name]
            start = now()
            result, selector = job()
            ns = now() - start
            if result != expected:
                raise AssertionError(f"Output mismatch from {name}")
            if repeat:
                elapsed[name].append(ns)
                if selector is not None:
                    stats = selector.stats
                    if sum(stats.calls) != len(records):
                        raise AssertionError("Wrong number of live calls")
                    counts[name].append(stats._asdict())
            del result, selector
    typical = {name: median(times) for name, times in elapsed.items()}
    fixed = min((m.__name__ for m in methods), key=typical.__getitem__)
    return dict(fixed_winner=fixed, methods=[m.__name__ for m in methods],
                median_ms={k: t / 1e6 for k, t in typical.items()},
                fixed_over_selector={k: typical[fixed] / typical[k] for k in counts},
                trials_ns=elapsed, observations=counts,
                hindsight_choices=dict(Counter(methods[i].__name__ for i in plan)))


def display(report):
    times = report["median_ms"]
    fixed = report["fixed_winner"]
    print(f"{report['operation']:<12} {report['stream']:<10} {fixed:<12} "
          f"{times[fixed]:9.3f} {times['online']:9.3f} {times['keyed']:9.3f} "
          f"{times['hindsight']:10.3f} {times[fixed]/times['keyed']:9.2f}x")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--size", type=int, help="Requests per stream, divisible by four")
    parser.add_argument("--rounds", type=int)
    parser.add_argument("--passes", type=int, help="Independent hindsight calibration passes")
    parser.add_argument("--seed", type=int, default=90371)
    parser.add_argument("--case", choices=CASES, default=tuple(CASES), nargs="+")
    parser.add_argument("--stream", choices=STREAMS, default=STREAMS, nargs="+")
    args = parser.parse_args()
    size = args.size if args.size is not None else 64 if args.quick else 256
    rounds = args.rounds if args.rounds is not None else 1 if args.quick else 3
    passes = args.passes if args.passes is not None else 1 if args.quick else 3
    if min(size, rounds, passes) < 1 or size % 4:
        parser.error("Use positive rounds, passes and a positive multiple of four for size")
    runtime = dict(implementation=platform.python_implementation(), python=platform.python_version(),
                   system=platform.system(), architecture=platform.machine())
    if not args.json:
        print(f"{size} calls per stream, median milliseconds of {rounds} rounds")
        print("operation    stream     fixed method     fixed    online     keyed  hindsight  fixed/key")
    reports = []
    for name in args.case:
        case = CASES[name]
        for profile in args.stream:
            records = requests(case, profile, size, args.seed)
            result = trial(case, records, rounds, passes, Random(args.seed + 2))
            result.update(operation=name, stream=profile)
            if args.json:
                reports.append(result)
            else:
                display(result)
            del records
    if args.json:
        print(json.dumps(dict(runtime=runtime, size=size, rounds=rounds, passes=passes,
                              seed=args.seed, reports=reports), indent=2))


if __name__ == "__main__":
    main()
