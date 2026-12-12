"""Measure complete streams of distinct half-open utilization queries."""
import argparse
import csv
from functools import partial
from itertools import accumulate
from pathlib import Path
from random import Random
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns

if __package__:
    from .windows import Columns, IntervalIndex, RankBlocks, Utilization, WindowPlan
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from windows import Columns, IntervalIndex, RankBlocks, Utilization, WindowPlan

from speedups.intervals import _Peaks  # Same peak structure for the prefix control.

DAY = 86400
SEED = 271829


def sessions(seed):
    """Four weeks of charging sessions, imported in daily batches."""
    rng = Random(seed)
    rows = []
    for day in range(28):
        count = rng.randint(230, 400) if day % 7 < 5 else rng.randint(60, 150)
        for _ in range(count):
            hour = rng.choice((8, 8, 12, 17, 17, rng.randrange(6, 21)))
            start = day * DAY + hour * 3600 + rng.randrange(-3000, 3001)
            duration = (rng.randrange(8, 15) * 3600 if rng.random() < 0.035
                        else rng.randrange(300, 4000))
            if rng.random() < 0.3:
                start -= start % 300
                duration -= duration % 300
            rows.append((start, start + duration))
    return tuple(rows)


def workloads(seed):
    rng = Random(seed + 1)

    def narrow():
        return rng.randrange(28 * DAY), rng.randint(5, 120)

    def broad():
        return rng.randrange(6 * DAY), rng.randint(12 * DAY, 22 * DAY)

    def detail(day=9):
        return (day * DAY + 7 * 3600 + rng.randrange(-1500, 1500),
                rng.randrange(9000, 16200))

    def windows(pairs):
        seen, values = set(), []
        for a, duration in pairs:
            while (a, a + duration) in seen:
                a += 1
            seen.add((a, a + duration))
            values.append((a, a + duration))
        return tuple(values)

    yield "single", windows([detail()])
    yield "narrow", windows(narrow() for _ in range(160))
    yield "few-wide", windows(broad() for _ in range(5))
    yield "wide", windows(broad() for _ in range(64))
    yield "burst", windows(detail() for _ in range(480))
    yield "roaming", windows(detail(i % 28) for i in range(480))
    yield "mixed", windows([narrow() for _ in range(32)] +
                           [detail() for _ in range(160)] + [broad() for _ in range(42)])
    yield "visits", windows(detail(day) for day in rng.sample(range(28), 28)
                            for _ in range(rng.randint(2, 6)))


class Filter:
    """One-off competitor. Scan a valid immutable snapshot, sort only matches."""
    def __init__(self, rows):
        self.rows = rows

    def query(self, a, b):
        return Columns((s, e) for s, e in self.rows if s < b and e > a).query(a, b)


class Prefix(Columns):
    """Eager control with cumulative sums and peak depth at every start."""
    def __init__(self, intervals):
        super().__init__(intervals)
        s, e = self.starts, self.ends
        self.x = list(accumulate(s, initial=0))
        self.y = list(accumulate(e, initial=0))
        self.gaps, depth = [0], []
        ended = gap = 0
        for i, t in enumerate(s):
            while e[ended] <= t:
                ended += 1
            depth.append(i + 1 - ended)
            if i and t > e[i - 1]:
                gap += t - e[i - 1]
            self.gaps.append(gap)
        self.peaks = _Peaks(depth)

    def scan(self, q):
        left, right, lo, hi, first, last = q
        total = (self.y[last] - self.y[lo] + (hi - last) * right
                 - self.x[hi] + self.x[first] - (first - lo) * left)
        span = right - left - self.gaps[hi] + self.gaps[lo + 1]
        peak = hi - lo if first == hi else max(first - lo, self.peaks.maximum(first, hi - 1))
        return Utilization(hi - lo, total, span, peak)


class FirstWide:
    def __init__(self, columns):
        self.columns = columns
        self.summary = None

    def query(self, q):
        if self.summary is None:
            self.summary = RankBlocks(self.columns)
        return self.summary.scan(q)


class OnDemand(WindowPlan):
    """Build summaries on first use and index a region after a short run."""

    def __init__(self, rows, *, need=1):
        super().__init__(rows, compact=False)
        self.wide = FirstWide(self.columns)
        self.need = need
        self.previous = None
        self.run = 0

    def _index(self, first, last, q):
        if self.need > 1:
            self.run = self.run + 1 if first == self.previous else 1
            self.previous = first
        entry = self.gates.get(first)
        if entry is None:
            if self.need > 1 and self.run < self.need:
                return self.columns.scan(q)
            c = self.columns
            region = zip(c.starts[first:last], c.ends[first:last])
            entry = first, last, IntervalIndex(region)
            self.gates[first] = entry
        self.hot[0] = entry
        return entry[2].query(q[0], q[1])

    def built_rows(self):
        broad = len(self.columns.starts) if self.wide.summary is not None else 0
        return broad + sum(j - i for i, j, _ in self.gates.values())


METHODS = {
    "filter": Filter,
    "columns": Columns,
    "eager": IntervalIndex,
    "blocks": lambda rows: RankBlocks(Columns(rows)),
    "prefix": Prefix,
    "quoted": partial(WindowPlan, block=0, commit=False),
    "global": partial(WindowPlan, block=0),
    "local": partial(WindowPlan, compact=False),
    "first": OnDemand,
    "repeat": partial(OnDemand, need=3),
    "transfer": WindowPlan,
}


def profile(seed, rounds):
    rows = sessions(seed)
    rng = Random(4011)
    for name, windows in workloads(seed):
        reference = IntervalIndex(rows)
        expected = [reference.query(*q) for q in windows]
        del reference
        for rep in range(rounds + 1):
            order = list(METHODS)
            rng.shuffle(order)
            for slot, label in enumerate(order):
                construct = METHODS[label]
                wall = perf_counter_ns()
                start = process_time_ns()
                engine = construct(rows)
                setup = process_time_ns()
                answers = [engine.query(a, b) for a, b in windows]
                end = process_time_ns()
                elapsed = perf_counter_ns() - wall
                if answers != expected:
                    raise AssertionError((name, label))
                built = engine.built_rows() if isinstance(engine, WindowPlan) else (
                    len(rows) if label in ("eager", "blocks", "prefix") else 0)
                del engine, answers
                if rep:
                    yield dict(seed=seed, workload=name, rows=len(rows), queries=len(windows),
                               round=rep, position=slot + 1, method=label, indexed_rows=built,
                               setup_cpu_ns=setup - start, stream_cpu_ns=end - setup,
                               total_cpu_ns=end - start, total_wall_ns=elapsed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--csv", action="store_true", help="write raw measurements to stdout")
    parser.add_argument("--quick", action="store_true", help="one measured round")
    args = parser.parse_args()
    rows = list(profile(args.seed, 1 if args.quick else 5))
    if args.csv:
        out = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
        return
    print("Median total CPU ms, including setup and all routing")
    print(f"{'workload':10}{'queries':>8}", *(f"{m:>9}" for m in METHODS))
    for name in dict.fromkeys(r["workload"] for r in rows):
        group = [r for r in rows if r["workload"] == name]
        times = [median(r["total_cpu_ns"] for r in group if r["method"] == m)
                 for m in METHODS]
        print(f"{name:10}{group[0]['queries']:8}", *(f"{t/1e6:9.3f}" for t in times))


if __name__ == "__main__":
    main()
