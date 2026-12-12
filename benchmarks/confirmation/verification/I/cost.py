"""A bounded comparison on fresh ordinary lists. Inputs and validation are untimed."""
import csv
from itertools import permutations
from operator import itemgetter
from random import Random
from statistics import median
from time import perf_counter_ns
import sys

from check import load, require

N, WIDTH = 512, 4096


def fixture(period, fresh):
    def make(i):
        return i, bytes([65+i]) * WIDTH

    group = [make(i) for i in range(period)]
    if not fresh:
        return [group[i % period] for i in range(N)]
    rows = [make(i % period) for i in range(N)]
    if period == 1:
        # Both one-key inputs enter exactly the same unconditional shortcut.
        rows[0] = rows[1] = rows[-1] = group[0]
    return rows


def total(row):
    return sum(row[1])


def mapped(fn, rows):
    return list(map(fn, rows)), len(rows)


def comprehension(fn, rows):
    return [fn(x) for x in rows], len(rows)


def measure(target):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["operation", "period", "allocation", "method", "median_ns",
                     "min_calls", "max_calls", *(f"r{i}_ns" for i in range(1, 7))])
    methods = {"map": mapped, "comprehension": comprehension, "K": target.run}
    order = list(permutations(methods))
    rng = Random(70143)
    for op, fn in (("field", itemgetter(0)), ("sum", total)):
        for period in (1, 17):
            expected = [i % period if op == "field" else (65 + i % period)*WIDTH for i in range(N)]
            for fresh in (False, True):
                controls = fixture(period, fresh)
                distinct = N - 2 if fresh and period == 1 else N if fresh else period
                require(len({id(x) for x in controls}) == distinct, "row identity count")
                require(len({id(x[1]) for x in controls}) == distinct, "payload identity count")
                del controls
                times = {name: [] for name in methods}
                counts = {name: [] for name in methods}
                rng.shuffle(order)
                for trial, rotation in enumerate([order[-1]] + order):
                    for name in rotation:
                        run = methods[name]
                        rows = fixture(period, fresh)
                        t = perf_counter_ns()
                        answers, calls = run(fn, rows)
                        elapsed = perf_counter_ns() - t
                        require(answers == expected, "cost answer")
                        require(type(calls) is int and period <= calls <= N, "cost calls")
                        if period == 1 and name == "K":
                            require(calls == 1, "one-key branch")
                        if trial:
                            times[name].append(elapsed)
                            counts[name].append(calls)
                        del rows, answers
                for name in methods:
                    data = times[name]
                    writer.writerow([op, period, "equal" if fresh else "aliases", name,
                                     median(data), min(counts[name]), max(counts[name]), *data])


if __name__ == "__main__":
    measure(load(sys.argv[1] if len(sys.argv) > 1 else None))
