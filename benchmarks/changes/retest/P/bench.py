"""Time only streams whose complete outputs match fast direct evaluation."""
import argparse
import csv
from itertools import permutations
import os
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

if __package__:
    from .cases import comparisons
    from .witness import METHODS, direct, source_digest, verify
else:
    from cases import comparisons
    from witness import METHODS, direct, source_digest, verify


def measure(seed):
    rng = Random(seed)
    for name, evaluate, initial, frames in comparisons(seed):
        reference = initial.copy(), [(d.copy(), ids.copy()) for d, ids in frames]
        truth = list(direct(evaluate, initial, iter(frames)))
        orders = list(permutations(METHODS))
        rng.shuffle(orders)
        warmup = [rng.sample(list(METHODS), len(METHODS)) for _ in range(2)]
        for rep, order in enumerate(warmup + orders, -1):
            for position, label in enumerate(order, 1):
                method = METHODS[label]
                start = perf_counter_ns()
                result = list(method(evaluate, initial, iter(frames)))
                elapsed = perf_counter_ns() - start
                if (initial, frames) != reference:
                    raise AssertionError((name, label, "input changed"))
                if verify(result, truth):
                    raise AssertionError((name, label, "wrong answer"))
                del result
                if rep > 0:
                    yield seed, name, rep, position, label, elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", action="append", type=int)
    parser.add_argument("--csv", action="store_true")
    args = parser.parse_args()
    seeds = args.seed or [399989, 771217]
    rows = [r for seed in seeds for r in measure(seed)]
    metadata = (sys.version.split()[0], os.environ.get("PYTHONHASHSEED", "unset"), source_digest())
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("python", "hashseed", "E_sha256", "seed", "case", "round",
                         "position", "method", "elapsed_ns"))
        writer.writerows(metadata + row for row in rows)
        return
    print("Python, hash seed and E digest", *metadata)
    print("Median full-stream ms. Ratios above 1 mean E took longer.")
    print("    seed case             direct  validate        E  E/direct  E/validate")
    for seed, name in dict.fromkeys(r[:2] for r in rows):
        times = [median(r[5] for r in rows if r[:2] == (seed, name) and r[4] == m) / 1e6
                 for m in METHODS]
        d, v, e = times
        print(f"{seed:8} {name:15} {d:8.3f} {v:9.3f} {e:8.3f} {e/d:9.2f} {e/v:11.2f}")


if __name__ == "__main__":
    main()
