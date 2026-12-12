"""Generated end-to-end comparisons. Run python3 -B bench.py for Markdown."""
import argparse
import gc
from itertools import chain, islice
from random import Random
from statistics import median
from time import process_time_ns
import tracemalloc

if __package__:
    from .rankmerge import Plan, online
    from .probes import below, changed
    from .lottery import Lottery, expected_bound
else:
    from rankmerge import Plan, online
    from probes import below, changed
    from lottery import Lottery, expected_bound


N = 512
PRIORITIES = (
    (384, 385, 128, 256, 386, 2, 300, 126),
    (128, 256, 384, 129, 127, 257, 130, 258),
    (384, 129, 257, 386, 128, 130, 388, 307),
)
HITS = (("front", 0), ("second", 128), ("recent", 384), ("tight", 385),
        ("shared", 257), ("unlisted", 479), ("miss", None))


def controls(n, hints):
    # Precompute independently completed permutations, even for the control
    # that deliberately repeats probes until one permutation finishes.
    solo = [range(n)]
    solo.extend(tuple(dict.fromkeys(chain(row, range(n)))) for row in hints)
    turn = chain.from_iterable(zip(*solo))
    repeat = tuple(islice(turn, (n - 1) * len(solo) + 1))
    return solo[1], repeat


def hot_ranges(hints):
    result = []
    for i in sorted({0}.union(chain.from_iterable(hints))):
        if result and result[-1][1] == i:
            result[-1] = result[-1][0], i + 1
        else:
            result.append((i, i + 1))
    return tuple(result)


def frames(block):
    # Same-size canonical bytes, unique page numbers, distinct allocations.
    width = 4096
    rng = Random(17)
    left = b"".join(i.to_bytes(8, "little") + rng.randbytes(width - 8)
                    for i in range(N))[:-15]
    buf = bytearray(left)
    if block is not None:
        buf[block * width + 31] ^= 1
    right = bytes(buf)

    def native():
        return left != right

    def make_probe():
        return changed(N, width, left, right)

    return native, None, make_probe


def stock(block):
    # One distinct positive count per item before an optional stock deficit.
    width = 128
    values = list(range(1, N * width - 10))
    Random(13).shuffle(values)
    if block is not None:
        values[block * width + 3] *= -1

    def native():
        return min(values) < 0

    def direct():
        for value in values:
            if value < 0:
                return True
        return False

    def make_probe():
        return below(N, width, values)

    return native, direct, make_probe


def queries(fixture, block):
    native, direct, make = fixture(block)
    plan = Plan(N, *PRIORITIES)
    ready, lottery = plan.prepare(), Lottery(plan)
    solo, repeated = controls(N, PRIORITIES)
    unique = tuple(plan.blocks())
    hot = hot_ranges(PRIORITIES)
    draws = Random(487)

    def by_id(order):
        def query():
            test = make()
            for i in order:
                if test(i, i + 1):
                    return True
            return False

        return query

    def guard():
        test = make()
        for lo, hi in hot:
            if test(lo, hi):
                return True
        return native()

    return {"native": native, "linear": direct or by_id(range(N)),
            "solo": by_id(solo), "repeat": by_id(repeated),
            "atomic": by_id(unique), "guard": guard,
            "online": lambda: online(N, make(), *PRIORITIES),
            "fresh": lambda: Plan(N, *PRIORITIES).search(make()),
            "packed": lambda: ready(make()),
            "draw": lambda: lottery.search(make(), draws)}


def measure(cases, rounds, expected=None):
    # Input generation is outside the timer. Each timed call includes
    # creation of its own probe and view, if required.
    rng = Random(5921)
    keys = list(cases)
    loops = {}
    samples = {k: [] for k in keys}
    for k, fn in cases.items():
        fn()
        start = process_time_ns()
        result = fn()
        elapsed = process_time_ns() - start
        if expected is not None and result is not expected:
            raise AssertionError(k)
        del result
        loops[k] = min(512, max(1, 500_000 // max(1, elapsed)))
    for _ in range(rounds):
        rng.shuffle(keys)
        for k in keys:
            fn = cases[k]
            start = process_time_ns()
            for _ in range(loops[k]):
                if expected is None:
                    fn()
                elif fn() is not expected:
                    raise AssertionError(k)
            samples[k].append((process_time_ns() - start) / loops[k])
    return {k: median(samples[k]) / 1000 for k in cases}


def memory(fn):
    # A separate single invocation. No input-data allocations in this number.
    gc.collect()
    tracemalloc.start()
    try:
        value = fn()
        live, peak = tracemalloc.get_traced_memory()
        del value
        return live, peak
    finally:
        tracemalloc.stop()


def setup(rounds):
    rng = Random(17)
    dense = tuple(tuple(rng.sample(range(4096), 4096)) for _ in range(3))
    builders = {
        "512 guard": lambda: hot_ranges(PRIORITIES),
        "512 plan": lambda: Plan(N, *PRIORITIES),
        "512 packed": lambda: Plan(N, *PRIORITIES).prepare(),
        "512 lottery": lambda: Lottery(Plan(N, *PRIORITIES)),
        "4096 sparse packed": lambda: Plan(4096, *PRIORITIES).prepare(),
        "4096 dense packed": lambda: Plan(4096, *dense).prepare(),
        "4096 dense zip": lambda: tuple(dict.fromkeys(chain.from_iterable(
            zip(range(4096), *dense)))),
        "10^12 sparse packed": lambda: Plan(10**12, *PRIORITIES).prepare(),
    }
    print("\n## Construction\n")
    print("Generated hints are ready before timing. Separate traced allocations in bytes.\n")
    print("| Result | CPU µs | Live | Peak |")
    print("|---|---:|---:|---:|")
    for key, us in measure(builders, rounds).items():
        live, peak = memory(builders[key])
        print(f"| {key} | {us:.2f} | {live} | {peak} |")


def work():
    plan = Plan(N, *PRIORITIES)
    ratio, slots = expected_bound(plan)
    ready = plan.prepare()
    print("## Coverage\n")
    print(f"With {N} blocks and {plan.k} orders the sharp deterministic factor "
          f"is {plan.optimum}. The sharp expected factor is {ratio}, mixing "
          f"{slots} initial positions.\n")
    print("| Hit | Best solo rank | Repeated probes | Atomic probes | Packed calls "
          "| Packed blocks charged |")
    print("|---|---:|---:|---:|---:|---:|")
    _, repeat = controls(N, PRIORITIES)
    atomic = tuple(plan.blocks())
    totals = []
    for label, block in HITS:
        calls = []

        def test(lo, hi):
            calls.append(hi - lo)
            return block is not None and lo <= block < hi

        if ready(test) is not (block is not None):
            raise AssertionError(label)
        if block is None:
            rank, raw, once = N, len(repeat), N
        else:
            rank = min([block + 1] + [row.index(block) + 1
                                       for row in PRIORITIES if block in row])
            raw, once = repeat.index(block) + 1, atomic.index(block) + 1
        print(f"| {label} | {rank} | {raw} | {once} | {len(calls)} | {sum(calls)} |")
    end = 0
    for lo, hi in ready.ranges:
        end += hi - lo
        totals.append(end * (hi - lo))
    print(f"\nOver every possible singleton hit, equally weighted, "
          f"atomic work averages {(N+1)/2:.2f} blocks and packed work "
          f"averages {sum(totals)/N:.2f}.\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rounds", type=int, default=11)
    args = ap.parse_args()
    if args.rounds < 1:
        ap.error("rounds must be positive")
    print("# Reproducible measurements\n")
    print(f"Median process CPU microseconds per full query, {args.rounds} shuffled "
          "rounds. Timings depend on the interpreter, workload and machine.\n")
    work()
    print("## Whole queries\n")
    peaks = []
    for name, fixture in (("frames", frames), ("stock", stock)):
        for label, block in HITS:
            cases = queries(fixture, block)
            if name == "frames" and label == "front":
                print("| Case | " + " | ".join(cases) + " |")
                print("|---|" + "---:|" * len(cases))
            times = measure(cases, args.rounds, block is not None)
            print(f"| {name} {label} | " +
                  " | ".join(f"{t:.2f}" for t in times.values()) + " |")
            if block is None:
                peaks.append((name, [memory(cases[k])[1] for k in
                                     ("native", "guard", "online", "fresh", "packed", "draw")]))
    print("\n## Peak additional bytes on a miss\n")
    print("| Case | native | guard | online | fresh | packed | draw |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for name, values in peaks:
        print(f"| {name} | " + " | ".join(map(str, values)) + " |")
    setup(args.rounds)


if __name__ == "__main__":
    main()
