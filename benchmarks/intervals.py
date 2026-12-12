"""Compare utilization reports with direct sweeps and alternative range maxima."""
import argparse
import hashlib
import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from speedups import IntervalIndex


def direct(rows, a, b):
    # One clipped sweep. Sort end events ahead of any starts at the same time.
    if a >= b:
        return 0, 0, 0, 0
    edges = []
    total = 0
    for x, y in rows:
        if x < b and a < y and x < y:
            lo, hi = max(a, x), min(y, b)
            total += hi - lo
            edges.extend(((lo, 1), (hi, -1)))
    live = peak = covered = 0
    prev = a
    for t, change in sorted(edges):
        if live:
            covered += t - prev
        live += change
        if peak < live:
            peak = live
        prev = t
    return len(edges) // 2, total, covered, peak


class LinearPeaks:
    def __init__(self, d):
        self.d = d

    def maximum(self, l, r):
        return max(self.d[l:r + 1])


class FullTable:
    def __init__(self, d):
        self.rows = [d]
        step = 1
        while step < len(d):
            d = list(map(max, d, d[step:]))
            self.rows.append(d)
            step <<= 1

    def maximum(self, l, r):
        level = (r - l + 1).bit_length() - 1
        row = self.rows[level]
        return max(row[l], row[r - (1 << level) + 1])


class Linear(IntervalIndex):
    _peak_type = LinearPeaks


class Full(IntervalIndex):
    _peak_type = FullTable


def workload(n, queries, kind):
    rng = random.Random(8940)
    day = 86400 * (10**9)
    # One year of nanosecond timestamps. Physical memory depends on the events.
    rows = []
    for _ in range(n):
        t = rng.randrange(day * 365)
        rows.append((t, t + rng.randint(day // 72, day * 3)))
    windows = []
    for _ in range(queries):
        width = (rng.randint(day * 90, day * 270) if kind == "wide"
                 else rng.randint(day // 1440, day // 24))
        start = rng.randrange(day * 365 - width)
        windows.append((start, start + width))
    return rows, windows


def sample(rows, windows, shape, trials, with_direct):
    def report(idx):
        return [idx.query(a, b) for a, b in windows]

    ref = [direct(rows, a, b) for a, b in windows]
    methods = {}
    if with_direct:
        methods["direct"] = lambda: [direct(rows, a, b) for a, b in windows]
    tables = {"linear": Linear, "sparse": Full, "blocks": IntervalIndex}
    stats = {}
    for name, build in tables.items():
        table = build(rows)
        methods[name + "_warm"] = lambda table=table: report(table)
        methods[name + "_total"] = lambda build=build: report(build(rows))
        methods[name + "_build"] = lambda build=build: build(rows)
        stats[name] = (sum(map(len, table._peaks.rows[1:])) if name == "sparse"
                       else sum(map(len, table._peaks.levels)) if name == "blocks" else 0)
    ticks = {name: [] for name in methods}
    order = list(methods)
    rng = random.Random(1873)
    for repeat in range(trials + 1):
        rng.shuffle(order)
        for name in order:
            result = None
            start = time.perf_counter_ns()
            result = methods[name]()
            elapsed = time.perf_counter_ns() - start
            if name.endswith("_build"):
                result = report(result)
            if result != ref:
                raise AssertionError((name, repeat, shape))
            if repeat:
                ticks[name].append(elapsed)
    times = {k: statistics.median(v) for k, v in ticks.items()}
    return {"shape": shape, "windows": len(windows),
            "distinct_endpoints": len(table._times),
            "extra_peak_table_entries": stats,
            "answers_sha256": hashlib.sha256(json.dumps(ref).encode()).hexdigest(),
            "median_ms": {k: round(v / 1e6, 6) for k, v in times.items()},
            "samples_ns": ticks}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=8192)
    p.add_argument("--queries", type=int, default=256)
    p.add_argument("--trials", type=int, default=5)
    p.add_argument("--time-direct", action="store_true", help="also time repeated raw sweeps")
    a = p.parse_args()
    if min(a.jobs, a.queries, a.trials) < 1:
        p.error("all dimensions must be positive")
    data = {"python": platform.python_version(), "system": platform.system(),
            "architecture": platform.machine(), "jobs": a.jobs, "trials": a.trials,
            "seed": 8940, "workloads": []}
    for kind, count in (("wide", 1), ("short", a.queries), ("wide", a.queries)):
        rows, queries = workload(a.jobs, count, kind)
        data["workloads"].append(sample(rows, queries, kind, a.trials, a.time_direct or count == 1))
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
