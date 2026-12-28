"""Differential checks and a prototype for tied starts and departures."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from heapq import heappop, heappush
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations_with_replacement
from operator import index
from pathlib import Path
from sys import argv
from typing import NamedTuple


def load(root):
    path = Path(root) / "speedups" / "intervals.py"
    spec = spec_from_file_location("reviewed_intervals", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def oracle(rows, a, b):
    """Merge clipped intervals for coverage and expire ends for peak depth."""
    spans = sorted((max(a, x), min(b, y)) for x, y in rows
                   if max(a, x) < min(b, y))
    ends = []
    total = covered = peak = 0
    frontier = a
    for x, y in spans:
        total += y - x
        if y > frontier:
            covered += y - max(x, frontier)
            frontier = y
        while ends and ends[0] <= x:
            heappop(ends)
        heappush(ends, y)
        peak = max(peak, len(ends))
    return len(spans), total, covered, peak


class Grid(NamedTuple):
    first: int
    spacing: int
    amount: int
    count: int


def compress(changes, initial):
    """Keep a formula only if every interior change agrees with it."""
    if not changes:
        return None
    t, cumulative = changes[0]
    amount = cumulative - initial
    gap = changes[1][0] - t if len(changes) > 1 else 1
    for i in range(1, len(changes)):
        x, y = changes[i]
        if x - changes[i-1][0] != gap or y - changes[i-1][1] != amount:
            return tuple(changes)
    return Grid(t, gap, amount, len(changes))


class Plateaus:
    """Separate turnover within a constant depth from changes in depth."""

    def __init__(self, api, rows):
        self.result = api.Utilization
        self.empty = self.result(0, 0, 0, 0)
        events = defaultdict(lambda: [0, 0])
        for start, stop in rows:
            a, b = index(start), index(stop)
            if a > b:
                raise ValueError("reversed interval")
            if a != b:
                events[a][0] += 1
                events[b][1] += 1
        self.times, self.starts, self.depth = [], [], []
        self.total, self.covered, self.turnover = [], [], []
        count = height = area = union = 0
        pending = []
        for t in sorted(events):
            add, remove = events[t]
            if add == remove:
                count += add
                pending.append((t, count))
                continue
            if self.times:
                self.turnover.append(compress(pending, self.starts[-1]))
                pending = []
                if height:
                    length = t - self.times[-1]
                    area += length * height
                    union += length
            count += add
            height += add - remove
            self.times.append(t)
            self.starts.append(count)
            self.depth.append(height)
            self.total.append(area)
            self.covered.append(union)
        self.n = count
        # Use the original range maximum implementation on fewer depths.
        self.peaks = api._Peaks(self.depth)

    def __len__(self):
        return self.n

    def active(self, t):
        t = index(t)
        times = self.times
        if not times or t < times[0] or t >= times[-1]:
            return 0
        return self.depth[0 if len(times) == 2 else bisect_right(times, t)-1]

    def arrivals(self, i, t):
        """Count all starts through t, given its depth segment i."""
        extra = self.turnover[i]
        base = self.starts[i]
        if extra is None:
            return base
        if isinstance(extra, Grid):
            if t < extra.first:
                return base
            visits = (t - extra.first) // extra.spacing + 1
            return base + extra.amount * min(extra.count, visits)
        p = bisect_left(extra, (t + 1,))
        return extra[p-1][1] if p else base

    def query(self, start, stop):
        a, b = index(start), index(stop)
        if a > b:
            raise ValueError("reversed window")
        ts = self.times
        if not ts or a == b or b <= ts[0] or a >= ts[-1]:
            return self.empty
        a, b = max(a, ts[0]), min(b, ts[-1])
        i = 0 if len(ts) == 2 else bisect_right(ts, a)-1
        j = i if b <= ts[i+1] else bisect_left(ts, b, i+2)-1
        left = self.depth[i]
        hits = left + self.arrivals(j, b-1) - self.arrivals(i, a)
        if i == j:
            return self.result(hits, left*(b-a), b-a if left else 0, left)
        right = self.depth[j]
        pre, post = a-ts[i], b-ts[j]
        total = self.total[j] - self.total[i] + right*post - left*pre
        cover = self.covered[j] - self.covered[i]
        cover += (post if right else 0) - (pre if left else 0)
        return self.result(hits, total, cover, self.peaks.maximum(i, j))


class Coordinate:
    """Only the integer index protocol is available to the receiving code."""
    __hash__ = None

    def __init__(self, value):
        self.value = value

    def __index__(self):
        return self.value


def checked(api, rows, windows, probes, wrap=False):
    cast = Coordinate if wrap else int
    source = [(cast(x), cast(y)) for x, y in rows]
    current = api.IntervalIndex(iter(source))
    compact = Plateaus(api, iter(source))
    source.clear()
    expected = sum(x < y for x, y in rows)
    saved = []
    for tree in (current, compact):
        assert len(tree) == expected
    for t in probes:
        count = sum(a <= t < b for a, b in rows)
        for tree in (current, compact):
            got = tree.active(cast(t))
            if type(got) is not int or got != count:
                raise AssertionError((type(tree).__name__, "active", t, got, count))
    for a, b in windows:
        want = oracle(rows, a, b)
        for tree in (current, compact):
            got = tree.query(cast(a), cast(b))
            if (type(got) is not api.Utilization or any(type(v) is not int for v in got)
                    or got != want):
                raise AssertionError((type(tree).__name__, a, b, got, want))
            saved.append((got, want))
    assert all(got == want for got, want in saved)
    return current, compact


def raises(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError((fn, args, "expected", error))


def small(api):
    assert api.Utilization._fields == ("overlaps", "total", "covered", "peak")
    points = (-5, -1, 0, 4, 9)
    intervals = tuple((x, y) for x in points for y in points if x < y)
    probes = (-6, -5, -3, -1, 0, 1, 4, 8, 9, 10)
    windows = tuple(combinations_with_replacement(probes, 2))
    empties = tuple((x, x) for x in probes)
    n = 0
    for k in range(5):
        for chosen in combinations_with_replacement(intervals, k):
            rows = chosen[::-1] + empties
            checked(api, rows, windows, probes)
            n += 1
    print("small multisets", n, "windows", n*len(windows), "instants", n*len(probes))

    for make in (api.IntervalIndex, lambda data: Plateaus(api, data)):
        for rows in ((), empties, ((-5, 9), (-5, 9), (2, 2))):
            tree = make(rows)
            raises(ValueError, tree.query, 3, 2)
            raises(TypeError, tree.query, 1, 1.0)
            raises(TypeError, tree.active, "0")
        raises(ValueError, make, iter(((2, 2), (3, 2))))
        raises(TypeError, make, ((1, 1.0),))
    checked(api, (), windows, probes)
    example = ((0, 5), (0, 5), (5, 9), (5, 9), (5, 5), (1, 8))
    for tree in checked(api, example, windows, probes, wrap=True):
        assert tree.query(4, 6) == (5, 6, 2, 3)
        assert tree.query(5, 5) == (0, 0, 0, 0)
        assert tree.query(5, 6) == (3, 3, 1, 3)


def handoffs():
    # Uneven spacing and varying numbers of simultaneous replacements.
    active = [-90] * 5
    rows = []
    for t, k in ((-86, 3), (-81, 3), (-76, 3), (-69, 3), (-63, 4), (-54, 1)):
        for j in range(k):
            rows.append((active[j], t))
            active[j] = t
    rows.extend((x, -20) for x in active)
    # A gap, then periodic turnover with an unusually long final cell.
    rows.extend(((0, 4), (4, 7), (7, 10), (10, 69), (0, 69), (15, 15)))
    return tuple(rows)


def variants(api):
    rows = handoffs()
    ticks = sorted({p+d for row in rows for p in row for d in (-1, 0, 1)})
    windows = list(combinations_with_replacement(ticks, 2))
    original, compressed = checked(api, rows, windows, ticks)
    assert any(type(q) is tuple for q in compressed.turnover)
    assert any(isinstance(q, Grid) for q in compressed.turnover)
    factor, offset = (1 << 185) + 5, -(1 << 222)
    def shift(t):
        return factor*t + offset
    enlarged = tuple((shift(x), shift(y)) for x, y in reversed(rows)) * 3
    translated = [(shift(a), shift(b)) for a, b in windows]
    again, _ = checked(api, enlarged, translated, list(map(shift, ticks)), wrap=True)
    for (a, b), (x, y) in zip(windows, translated):
        n, total, cover, peak = original.query(a, b)
        assert again.query(x, y) == (3*n, 3*factor*total, factor*cover, 3*peak)
    print("irregular and rescaled windows", 2*len(windows))

    # Two nearly regular plateaus. A late error in either condition must
    # retain all start counts, including the regular-looking prefix.
    probes = tuple(range(-1, 18))
    for flat in (((0, 4), (4, 8), (8, 12), (12, 16), (0, 12), (12, 16)),
                 ((0, 4), (4, 8), (8, 13), (13, 16), (0, 16))):
        _, compact = checked(api, flat, combinations_with_replacement(probes, 2), probes)
        assert compact.times == [0, 16] and type(compact.turnover[0]) is tuple


def stats(index, peaks, times, depths):
    return (len(index), len(times), sum(d > 0 for d in depths[:-1]),
            sum(map(len, peaks.levels)))


def experiment(api):
    origin, width, count = -5000, 11, 1024
    end = origin + width*count
    rows = [(origin, end)] * 2
    for i in range(count):
        x = origin + width*i
        rows.extend(((x, x+width),) * 3)
        if i % 16 == 0:
            rows.append((x, x))
    starts = [origin + width*i + (i//4) % 2 for i in range(1, 513, 4)]
    windows = [(a, a + 257*width) for a in starts]
    windows += [(x, x) for x in starts]
    base, trial = checked(api, rows, windows, starts)
    assert trial.times == [origin, end]
    assert trial.turnover == [Grid(origin + width, width, 3, count-1)]
    print("nonempty rows, depth entries, positive segment products, peak cells")
    print("regular public", stats(base, base._peaks, base._times, base._depth))
    print("regular prototype", stats(trial, trial.peaks, trial.times, trial.depth))

    # Count the public search probes by replaying only its two bisect calls.
    class Probes:
        def __init__(self, times):
            self.times = times
            self.reads = 0

        def __len__(self):
            return len(self.times)

        def __getitem__(self, i):
            self.reads += 1
            return self.times[i]

    lookup = Probes(base._times)
    divisions = 0
    for a, b in windows[:len(starts)]:
        i = bisect_right(lookup, a)-1
        assert b > base._times[i+1]
        j = bisect_left(lookup, b, i+2)-1
        assert j > i
        divisions += (a >= origin + width) + (b-1 >= origin + width)
        assert base.query(a, b) == (5+3*(j-i), 5*(b-a), b-a, 5)
    print("regular nonempty windows", len(starts), "public bisect probes", lookup.reads,
          "prototype time probes in bisects", 0, "prototype spacing divisions", divisions)

    # Neutral handoffs and changing depths coexist across peak block seams.
    tiers = tuple((i, i+1) for i in range(4*129) for _ in range(1 + (i//4) % 4))
    edges = (-1, 0, 3, 4, 124, 127, 128, 129, 255, 256, 383, 384, 385, 510,
             511, 512, 515, 516, 517)
    base, trial = checked(api, tiers, combinations_with_replacement(edges, 2), edges)
    assert all(isinstance(turn, Grid) for turn in trial.turnover)
    print("tiered public", stats(base, base._peaks, base._times, base._depth))
    print("tiered prototype", stats(trial, trial.peaks, trial.times, trial.depth))

    # No neutral boundaries. Include block edges, ties and identical rows.
    nested = tuple((i, 259-i) for i in range(130))
    nested += nested[::5] + ((31, 31), (128, 128))
    probes = tuple(range(-1, 262, 7))
    edges = (-1, 0, 1, 31, 32, 63, 64, 95, 96, 127, 128, 129, 130, 131,
             159, 160, 191, 192, 223, 224, 255, 256, 258, 259, 260)
    base, trial = checked(api, nested, combinations_with_replacement(edges, 2), probes)
    assert base._times == trial.times and not any(trial.turnover)
    print("nested public", stats(base, base._peaks, base._times, base._depth))
    print("nested prototype", stats(trial, trial.peaks, trial.times, trial.depth))


def main():
    _, root = argv
    api = load(root)
    small(api)
    variants(api)
    experiment(api)
    print("PASS")


if __name__ == "__main__":
    main()
