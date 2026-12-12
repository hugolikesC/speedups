"""Small reproducible CPU comparisons on generic categorical records."""
from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
from collections import defaultdict
from random import Random
from statistics import median
from time import process_time_ns
from typing import NamedTuple

if __package__:
    from .windows import Windows
    from .cohorts import Ballot, Bulk, Report, Tally, Vote, positions
else:
    from windows import Windows
    from cohorts import Ballot, Bulk, Report, Tally, Vote, positions

FLAGS = tuple(f"f{i}" for i in range(12))
ALL = (1 << len(FLAGS)) - 1
FIXED = (ALL, 7)


class Query(NamedTuple):
    zone: int
    excluded_kind: int
    lo: int
    hi: int
    columns: int
    k: int


def records(n, seed=17):
    rng = Random(seed)
    rows = []
    for _ in range(n):
        row = {"zone": rng.randrange(4), "kind": rng.randrange(8),
               "delta": rng.randrange(-32768, 32768), "units": rng.randrange(256)}
        for name in FLAGS:
            v = rng.randrange(16)
            row[name] = None if v == 0 else v >= 8
        rows.append(row)
    return rows


def queries(rows, count, seed=71):
    """Broad filters, highly selective lookups and a fixed-rule control."""
    rng = Random(seed)
    broad, narrow, fixed = [], [], []
    for _ in range(count):
        row = rng.choice(rows)
        zone, skip = row["zone"], (row["kind"] + rng.randrange(1, 8)) % 8
        left, right = rng.randrange(-32768, -8192), rng.randrange(8192, 32768)
        width = rng.randrange(5, len(FLAGS) + 1)
        fields = sum(1 << b for b in rng.sample(range(len(FLAGS)), width))
        k = rng.randrange(2, width)
        broad.append(Query(zone, skip, left, right, fields, k))
        narrow.append(Query(zone, skip, row["delta"], row["delta"], fields, k))
        fixed.append(Query(zone, skip, left, right, *FIXED))
    return broad, narrow, fixed


def codes(row):
    """Pack a row once so the reference threshold needs only two popcounts."""
    yes = no = 0
    for j, f in enumerate(FLAGS):
        value = row[f]
        if value is True:
            yes |= 1 << j
        elif value is False:
            no |= 1 << j
    return yes, no


class Buckets:
    """One optimized ordinary scan, restricted to the chosen categorical bin."""
    def __init__(self, rows):
        self.data = defaultdict(list)
        for r in rows:
            self.data[r["zone"]].append((r["delta"], r["kind"], *codes(r), r["units"]))

    def query(self, q):
        zone, skip, lo, hi, bits, k = q
        y = z = u = wy = wz = wu = 0
        limit = bits.bit_count() - k + 1
        for v, kind, yes, no, w in self.data[zone]:
            if kind == skip or v < lo or v > hi:
                continue
            if (yes & bits).bit_count() >= k:
                y += 1
                wy += w
            elif (no & bits).bit_count() >= limit:
                z += 1
                wz += w
            else:
                u += 1
                wu += w
        return Report(Tally(y, z, u), Tally(wy, wz, wu))


class Ordered(Buckets):
    """Binary-search the exact interval, then test only candidate records."""
    def __init__(self, rows):
        super().__init__(rows)
        self.keys = {}
        for zone, group in self.data.items():
            group.sort()
            self.keys[zone] = [item[0] for item in group]

    def query(self, q):
        zone, skip, lo, hi, bits, k = q
        keys = self.keys[zone]
        start = bisect_left(keys, lo)
        stop = bisect_right(keys, hi)
        y = z = u = wy = wz = wu = 0
        limit = bits.bit_count() - k + 1
        # A list slice uses a C-level copy of the references.
        for _, kind, yes, no, w in self.data[zone][start:stop]:
            if kind == skip:
                continue
            if (yes & bits).bit_count() >= k:
                y += 1
                wy += w
            elif (no & bits).bit_count() >= limit:
                z += 1
                wz += w
            else:
                u += 1
                wu += w
        return Report(Tally(y, z, u), Tally(wy, wz, wu))


class Prefix:
    """Exploit knowing the fixed vote when building the ordered index."""
    def __init__(self, rows):
        raw = defaultdict(list)
        for r in rows:
            y, z = codes(r)
            t = 0 if y.bit_count() >= FIXED[1] else (
                1 if z.bit_count() > len(FLAGS) - FIXED[1] else 2)
            item = (r["delta"], t, r["units"])
            raw[r["zone"], None].append(item)
            raw[r["zone"], r["kind"]].append(item)
        self.data = {}
        for key, group in raw.items():
            running = [0] * 6
            keys, prefix = [], [tuple(running)]
            for v, t, w in sorted(group):
                running[t] += 1
                running[3 + t] += w
                keys.append(v)
                prefix.append(tuple(running))
            self.data[key] = keys, prefix

    def query(self, q):
        zone, skip, lo, hi, bits, k = q
        if (bits, k) != FIXED:
            raise ValueError("this control precomputes one known vote")
        values, sums = self.data[zone, None]
        a, b = sums[bisect_right(values, hi)], sums[bisect_left(values, lo)]
        values, sums = self.data.get((zone, skip), ((), ((0,) * 6,)))
        c, d = sums[bisect_right(values, hi)], sums[bisect_left(values, lo)]
        out = [a[j] - b[j] - c[j] + d[j] for j in range(6)]
        return Report(Tally(*out[:3]), Tally(*out[3:]))


class Packed:
    """Use public operators. Dynamic votes are rebuilt on every query."""
    def __init__(self, rows, fixed=False):
        self.index = Bulk.from_rows(rows, fields=("zone", "kind"), metrics=FLAGS,
                                    numbers=("delta",), weight="units")
        self.votes = tuple(self.index.metric(f) for f in FLAGS)
        self.fixed = Ballot(self.votes).at_least(FIXED[1]) if fixed else None

    def query(self, q):
        zone, skip, lo, hi, bits, k = q
        keep = self.index.select({"zone": zone}, exclude={"kind": skip},
                                 ranges={"delta": (lo, hi)})
        if self.fixed is None:
            vote = Ballot(self.votes[j] for j in positions(bits)).at_least(k)
        else:
            if (bits, k) != FIXED:
                raise ValueError("unexpected variable rule")
            vote = self.fixed
        return self.index.summarize(vote, keep)


class Hybrid:
    """Dynamic per-partition range queries, optionally with a fixed-rule index."""
    def __init__(self, rows, fixed=False, cutoff=96):
        self.index = Windows(rows, order="delta", metrics=FLAGS, partition="zone",
                             tag="kind", weight="units", cutoff=cutoff)
        self.fixed = self.index.freeze(FIXED[1]) if fixed else None

    def query(self, q):
        zone, skip, lo, hi, bits, k = q
        if self.fixed is None:
            return self.index.query(k, bits, partition=zone, low=lo, high=hi, exclude=[skip])
        if (bits, k) != FIXED:
            raise ValueError("unexpected variable rule")
        return self.fixed.query(partition=zone, low=lo, high=hi, exclude=[skip])


def dp_threshold(votes, k):
    """Conventional exact bitset dynamic program for at least k true flags."""
    def threshold(masks, t):
        out = [(1 << votes[0].n) - 1] + [0] * t
        for i, p in enumerate(masks):
            for j in range(min(i + 1, t), 0, -1):
                out[j] |= p & out[j - 1]
        return out[-1]

    return Vote(votes[0].n, threshold((v.yes for v in votes), k),
                threshold((v.no for v in votes), len(votes) + 1 - k))


class SortedBits:
    """Another packed index, with a conventional per-threshold recurrence."""
    def __init__(self, rows):
        groups = defaultdict(list)
        for r in rows:
            groups[r["zone"]].append(r)
        self.data = {}
        for key, records_ in groups.items():
            records_.sort(key=lambda row: row["delta"])
            idx = Bulk.from_rows(records_, metrics=FLAGS, fields=("kind",), weight="units")
            self.data[key] = [r["delta"] for r in records_], idx, tuple(idx.metric(f) for f in FLAGS)

    def query(self, q):
        zone, skip, lo, hi, bits, k = q
        keys, idx, flags = self.data[zone]
        left, right = bisect_left(keys, lo), bisect_right(keys, hi)
        keep = ((1 << right) - (1 << left)) & ~idx.match("kind", skip)
        rule = dp_threshold([flags[i] for i in positions(bits)], k)
        return idx.summarize(rule, keep)


def direct(rows, q):
    """One-off scan with no preprocessing, packing or indexing."""
    zone, skip, lo, hi, bits, k = q
    fields = [FLAGS[i] for i in positions(bits)]
    limit = len(fields) - k + 1
    yes = no = unknown = y = z = u = 0
    for row in rows:
        if row["zone"] != zone or row["kind"] == skip or not lo <= row["delta"] <= hi:
            continue
        a = b = 0
        for name in fields:
            v = row[name]
            a += v is True
            b += v is False
        if a >= k:
            yes += 1
            y += row["units"]
        elif b >= limit:
            no += 1
            z += row["units"]
        else:
            unknown += 1
            u += row["units"]
    return Report(Tally(yes, no, unknown), Tally(y, z, u))


def compare(calls, trials, same=True):
    """Warm once, then rotate order to limit bias from clock drift."""
    values = {name: fn() for name, fn in calls.items()}
    if same:
        reference = next(iter(values.values()))
        for name, answer in values.items():
            if answer != reference:
                raise RuntimeError(f"different answers in {name}")
    samples = {name: [] for name in calls}
    order = list(calls.items())
    for trial in range(trials):
        offset = trial % len(order)
        for name, fn in order[offset:] + order[:offset]:
            start = process_time_ns()
            result = fn()
            elapsed = process_time_ns() - start
            samples[name].append(elapsed)
            if same and result != values[name]:
                raise RuntimeError(f"unstable answer in {name}")
            del result
    return values, {name: median(times) / 1000 for name, times in samples.items()}


def report(label, method, n, q, build, run, reference):
    ratio = f"{reference / run:.3f}" if run else "-"
    print(f"{label}\t{method}\t{n}\t{q}\t{build:.1f}\t{run:.1f}\t"
          f"{build + run:.1f}\t{ratio}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=8192)
    parser.add_argument("--queries", type=int, default=48)
    parser.add_argument("--trials", type=int, default=5)
    opt = parser.parse_args()
    if min(opt.rows, opt.queries, opt.trials) < 1:
        parser.error("all arguments must be positive")
    data = records(opt.rows)
    broad, narrow, fixed = queries(data, opt.queries)
    print("case\tmethod\trows\tqueries\tbuild_us\tbatch_us\tsum_us\tvs_first_warm")
    factories = {
        "buckets": lambda: Buckets(data),
        "ordered": lambda: Ordered(data),
        "sorted_dp": lambda: SortedBits(data),
        "planes": lambda: Packed(data),
        "windows": lambda: Hybrid(data),
        "prefix": lambda: Prefix(data),
        "fixed_planes": lambda: Packed(data, True),
        "frozen": lambda: Hybrid(data, True),
    }
    engines, builds = compare(factories, opt.trials, same=False)
    modes = {
        "broad": (broad, ["buckets", "ordered", "sorted_dp", "planes", "windows"]),
        "narrow": (narrow, ["buckets", "ordered", "sorted_dp", "planes", "windows"]),
        "fixed": (fixed, ["buckets", "ordered", "prefix", "fixed_planes", "frozen"]),
    }
    for label, (batch, methods) in modes.items():
        calls = {name: lambda obj=engines[name]: [obj.query(q) for q in batch] for name in methods}
        _, times = compare(calls, opt.trials)
        for name in methods:
            report(label, name, opt.rows, len(batch), builds[name], times[name], times[methods[0]])

    # These two methods start with the same prepacked columns and subset choices.
    plans = [(tuple(engines["planes"].votes[i] for i in positions(q.columns)), q.k) for q in broad]
    _, times = compare({
        "bitset_dp": lambda: [dp_threshold(v, k) for v, k in plans],
        "bit_adders": lambda: [Ballot(v).at_least(k) for v, k in plans]
    }, opt.trials)
    for name, run in times.items():
        report("votes", name, opt.rows, len(plans), 0, run, times["bitset_dp"])

    one = broad[0]
    _, times = compare({
        "direct": lambda: direct(data, one),
        "ordered": lambda: engines["ordered"].query(one),
        "windows": lambda: engines["windows"].query(one),
    }, opt.trials)
    for name, run in times.items():
        report("single", name, opt.rows, 1, builds.get(name, 0), run, times["direct"])


if __name__ == "__main__":
    main()
