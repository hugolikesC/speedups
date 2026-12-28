"""Exact cumulative threshold reports. Optionally pass the original experiment.py."""

import sys
from dataclasses import dataclass
from itertools import accumulate, product, repeat
from math import isqrt
from operator import itemgetter
from pathlib import Path
from random import Random


@dataclass
class Work:
    samples: int = 0
    declined: bool = False
    resumed: int = 0      # number of ticks handed back to scalar processing
    reads: int = 0
    tests: int = 0        # tests extending a run of equal first differences
    runs: int = 0
    pivots: int = 0       # divisions to locate a possible turn
    turns: int = 0
    forecasts: int = 0    # horizon queries at a future tick
    inversions: int = 0   # exact inversions of a band boundary
    roots: int = 0        # exact square roots used to locate a band crossing
    seeks: int = 0        # binary searches for a new band
    comparisons: int = 0  # all comparisons against thresholds
    updates: int = 0      # balance and first-moment advances
    posts: int = 0        # count and first-moment updates
    jumps: int = 0
    templates: int = 0


def _progressions(src, w):
    n = 0
    for x in src:
        w.reads += 1
        if n >= 2:
            w.tests += 1
            if x - prev != step:
                w.runs += 1
                yield n, first, step
                n = 0
        if n == 0:
            first, step = x, 0
        elif n == 1:
            step = x - prev
        prev, n = x, n + 1
    if n:
        w.runs += 1
        yield n, first, step


def _monotone(src, w):
    # Split when the increments change sign, before checking band endpoints.
    for n, x, d in _progressions(src, w):
        if x*d < 0:
            w.pivots += 1
            pivot = 1 + abs(x)//abs(d)
            if pivot < n:
                w.turns += 1
                yield pivot, x, d
                n, x = n - pivot, x + pivot*d
        yield n, x, d


def _irregular(src, w):
    if len(src) < 24:
        return True
    w.samples = 24
    a, b = src[:2]
    bends, step = 0, b - a
    for i in range(2, 24):
        c = src[i]
        change = c - b
        bends += change != step
        b, step = c, change
    return bends >= 6


class _Bands:
    def __init__(self, cuts, order, w):
        self.cuts, self.order, self.w = cuts, order, w
        m = len(cuts) + 1
        self.freq, self.sums, self.cache = [0]*m, [0]*m, [None]*m
        self.k, self.left = None, 0
        self.rows = []

    def le(self, y, i):
        self.w.comparisons += 1
        return y <= self.cuts[i]

    def enter(self, y, change, tick, total):
        # A positive move can only cross the upper boundary, and vice versa.
        # Try the adjacent band before searching the remaining side.
        k, m = self.k, len(self.cuts)
        if k is None:
            lo, hi = 0, m
        elif change > 0:
            if k == m or self.le(y, k):
                return total
            lo = hi = k+1
            if lo < m and not self.le(y, lo):
                lo, hi = lo+1, m
        elif change < 0:
            if not k or not self.le(y, k-1):
                return total
            lo = hi = k-1
            if hi and self.le(y, hi-1):
                lo, hi = 0, hi-1
        else:
            return total
        self.flush(tick, total)
        if lo < hi:
            self.w.seeks += 1
        while lo < hi:
            mid = (lo + hi)//2
            if self.le(y, mid):
                hi = mid
            else:
                lo = mid+1
        self.k = lo
        return 0

    def flush(self, end, total):
        # At most one histogram entry and output run per contiguous band.
        if end == self.left:
            return
        length, self.left = end-self.left, end
        k = self.k
        self.w.posts += 1
        self.freq[k] += length
        self.sums[k] += total
        row = self.cache[k]
        if row is None:
            row = self.cache[k] = tuple(int(i < k) for i in self.order)
            self.w.templates += 1
        if length == 1:
            self.rows.append(row)
        else:
            self.rows.extend(repeat(row, length))

    def finish(self, final, rates):
        # A plan at index i is active precisely in bands k > i.
        m = len(self.cuts)
        state, charge = [final] + [0]*m, [sum(self.sums)] + [0]*m
        count = total = 0
        for i in reversed(range(m)):
            count += self.freq[i+1]
            total += self.sums[i+1]
            state[i+1] = count
            charge[i+1] = rates[i]*(total - self.cuts[i]*count)
        return tuple(state), tuple(charge), tuple(self.rows)


def _at(balance, x, d, n):
    return balance + n*x + d*(n*(n-1)//2)


def _length(bands, balance, x, d, n):
    # The first level is in this band. Require at least eight good ticks.
    if not (x or d):
        return n
    if x > 0 or (x == 0 and d > 0):
        if bands.k == len(bands.cuts):
            return n
        budget = bands.cuts[bands.k] - balance
    else:
        if not bands.k:
            return n
        x, d = -x, -d
        budget = balance - bands.cuts[bands.k-1] - 1

    def fits(k):
        bands.w.forecasts += 1
        bands.w.comparisons += 1
        return _at(0, x, d, k) <= budget

    if not fits(8):
        return 1
    if n == 8 or fits(n):
        return n
    bands.w.inversions += 1
    if not d:
        return budget//x
    bands.w.roots += 1
    b = 2*x - d
    disc = b*b + 8*d*budget
    # Largest k with d*k*k + b*k <= 2*budget on the rising part.
    if d > 0:
        return (isqrt(disc) - b)//(2*d)
    return (b - 1 - isqrt(disc-1))//(-2*d)


def report(src, balance, cuts, rates, order, method="auto"):
    """Return (states, charges, dense ordered rows) and deterministic work counts.

    Inputs are integers. Cuts are nondecreasing, with a rate for each one.
    Order gives zero-based indices into cuts, including any desired repeats.
    """
    if method not in ("bucket", "jump", "auto"):
        raise ValueError(method)
    w = Work()
    bands = _Bands(cuts, order, w)
    w.declined = method == "auto" and _irregular(src, w)
    done = total = 0
    if method != "bucket" and not w.declined:
        for n, x, d in _monotone(src, w):
            pause = 0
            while n:
                current = balance + x
                total = bands.enter(current, x, done, total)
                k = 1
                if n >= 8 and not pause:
                    k = _length(bands, balance, x, d, n)
                    if k == 1:
                        pause = 8
                if k == 1:
                    balance = current
                    total += balance
                else:
                    w.jumps += 1
                    total += (k*balance + x*(k*(k+1)//2)
                              + d*((k-1)*k*(k+1)//6))
                    balance = _at(balance, x, d, k)
                w.updates += 1
                done += k
                n, x, pause = n-k, x+k*d, max(0, pause-k)
            if method == "auto" and done >= 64 and not w.jumps:
                w.resumed = len(src) - done
                break
    w.reads += len(src) - done
    w.updates += len(src) - done
    for i in range(done, len(src)):
        change = src[i]
        balance += change
        total = bands.enter(balance, change, i, total) + balance
    bands.flush(len(src), total)
    return bands.finish(balance, rates), w


def workload(seed, kind):
    """Sixteen alternative storage quotas for a synthetic build archive."""
    rng = Random(seed)
    start = 1_000_000
    spacing = 16 if kind == "rapid" else 12288
    cuts = tuple(start + i*spacing + rng.randrange(spacing) for i in range(16))
    rates = tuple(rng.randrange(1, 10) for _ in cuts)
    perm = list(range(len(cuts)))
    rng.shuffle(perm)
    order = tuple(perm + [perm[-1], perm[0]])
    src = []
    if kind == "rapid":
        for _ in range(64):
            src.extend(31 - 2*t for t in range(32))
    else:
        for _ in range(4):
            scale = rng.randrange(1, 4)
            if kind == "steps":
                src.extend([256*scale]*256 + [-256*scale]*256)
            elif kind in ("curves", "noise"):
                src.extend(scale*(511 - 2*t) for t in range(512))
            else:
                raise ValueError(kind)
        if kind == "noise":
            rng.shuffle(src)
    return tuple(src), start, cuts, rates, order


def oracle(src, start, cuts, rates, order):
    state, cost, rows = [start] + [0]*len(cuts), [0]*(1+len(cuts)), []
    for x in src:
        state[0] += x
        cost[0] += state[0]
        flags = []
        for i, (cut, rate) in enumerate(zip(cuts, rates), 1):
            extra = max(0, state[0] - cut)
            flags.append(int(extra > 0))
            state[i] += flags[-1]
            cost[i] += extra*rate
        rows.append(tuple(flags[i] for i in order))
    return tuple(state), tuple(cost), tuple(rows)


def _graph(src, start, cuts, rates, order):
    def tier(limit, rate):
        def apply(days, volume):
            if volume > limit:
                return days + 1, 1, rate*(volume-limit)
            return days, 0, 0
        return apply

    nodes = [(lambda s, x: (s+x, s+x, s+x), start, (0,))]
    nodes.extend((tier(q, rate), 0, (1,)) for q, rate in zip(cuts, rates))
    return src, tuple(nodes), tuple(2+i for i in order)


def share_sinks(evaluate, source, nodes, sinks):
    """Present each output once to the scheduler, then restore order and copies."""
    unique = {}
    gather = tuple(unique.setdefault(q, len(unique)) for q in sinks)
    if len(unique) == len(sinks):
        return evaluate(source, nodes, sinks)
    (states, charges, rows), work = evaluate(source, nodes, tuple(unique))
    return (states, charges, tuple(map(itemgetter(*gather), rows))), work


def choose(run, source, nodes, sinks):
    """Select an existing mode when repeated output IDs alone risk a bailout."""
    default = ("jump", None, 0)
    if len(source) < 48:
        return default
    ids = tuple(dict.fromkeys(sinks))
    stop = len(nodes)//2
    if (len(sinks) == len(ids) or
            sum(0 < q <= stop for q in sinks) == sum(0 < q <= stop for q in ids)):
        return default
    # Leave any real early fan-out under the original memory guard.
    seen = set(ids)
    for _, _, parents in nodes:
        for p in parents:
            if 0 < p <= stop:
                if p in seen:
                    return default
                seen.add(p)
    (_, _, (a, b, c)), pilot = run(source[:3], nodes, ids, "direct")
    bends = sum(x+z != 2*y for x, y, z in zip(a, b, c))
    return ("force" if 2*bends < len(ids) else "jump"), pilot, bends


def _fanout(run, details=False):
    def flip(gain):
        def toggle(s, x):
            y = gain*x-s
            return y, y, y
        return toggle, 0, (0,)

    total = lambda s, x: (s+x, s+x, s)
    mixed = (flip(1),) + tuple((total, i, (0,)) for i in range(31))
    churn = tuple(flip(i+1) for i in range(32))
    sinks = (*range(1, 33), 1)
    normal = (1,)*2048
    masked = (0,)*3 + normal[3:]
    saved = []
    for name, source, nodes in (("mixed", normal, mixed), ("oscillating", normal, churn),
                                ("masked", masked, churn)):
        expected, _ = run(source, nodes, sinks, "direct")
        cached, cache = run(source, nodes, sinks, "memo")
        assert cache.scalar + cache.hits == len(source)*len(nodes)
        raw, before = run(source, nodes, sinks)
        restored, after = share_sinks(run, source, nodes, sinks)
        forced, force = run(source, nodes, sinks, "force")
        method, pilot, bends = choose(run, source, nodes, sinks)
        chosen, w = run(source, nodes, sinks, method)
        assert expected == cached == raw == restored == forced == chosen
        saved.append((expected, restored, chosen))
        if details:
            for variant, cost in zip(("memo", "raw", "compact", "force", "pilot", "chosen"),
                                     (cache, before, after, force, pilot, w)):
                print(" ", name, variant, cost)
        print(name, "raw/compact/force/chosen calls including pilot, raw/compact peak spans",
              before.scalar+before.probes, after.scalar+after.probes,
              force.scalar+force.probes, w.scalar+w.probes+pilot.scalar,
              before.peak, after.peak)
        print("  compact/restored cells, pilot cells/calls/bends, choice, memo misses/keys",
              after.outputs, before.outputs, pilot.outputs, pilot.scalar, bends, method,
              cache.scalar, cache.keys)
    assert all(a == b == c for a, b, c in saved)
    assert choose(run, normal, mixed, sinks[:-1])[1] is None
    used = mixed[:-1] + ((total, 0, (1,)),)
    assert choose(run, normal, used, sinks)[1] is None


class _Tape:
    """Independently count source items obtained via iteration, index or slice."""
    def __init__(self, seq):
        self.seq, self.reads = seq, 0

    def __len__(self):
        return len(self.seq)

    def __getitem__(self, i):
        x = self.seq[i]
        self.reads += len(x) if isinstance(i, slice) else 1
        return x


def _verify(data):
    src, start, cuts, rates, order = data
    expected = oracle(*data)
    levels = accumulate(src, initial=start)
    next(levels)
    bands = [sum(c < y for c in cuts) for y in levels]
    posts = int(bool(bands)) + sum(a != b for a, b in zip(bands, bands[1:]))
    saved = []
    for mode in ("bucket", "jump", "auto"):
        tape = _Tape(src)
        result, w = report(tape, start, cuts, rates, order, mode)
        assert tape.reads == w.reads + w.samples
        assert result == expected and type(result) is tuple
        assert all(type(row) is tuple for row in result[2])
        assert all(type(v) is int for row in set(result[2]) for v in row)
        assert w.jumps <= w.updates <= len(src)
        assert w.posts == posts <= w.updates
        assert w.templates == len(set(bands))
        saved.append((result, w))
    assert all(result == expected for result, _ in saved)
    return expected, [w for _, w in saved]


def _roots():
    # Enumerate levels independently of the closed form on both sides of ties.
    slopes = ((0, 1), (1, 0), (9, 5), (33, -1), (160, -5),
              (10**40, -10**35), (10**30, 10**33))
    for sign, (x, d) in product((-1, 1), slopes):
        origin = -sign*10**60
        src = tuple(sign*(x + i*d) for i in range(33))
        levels = list(accumulate(src, initial=origin))[1:]
        for tick, gap in product((7, 8, 9, 16, 31, 32), (-1, 0, 1)):
            cut = levels[tick-1] + gap
            bands = _Bands((cut,), (), Work())
            bands.enter(levels[0], src[0], 0, 0)
            valid = 0
            for y in levels:
                if (y > cut) != (levels[0] > cut):
                    break
                valid += 1
            got = _length(bands, origin, src[0], sign*d, len(src))
            assert got == (1 if valid < 8 else valid)


def _check():
    _roots()
    # Endpoints in one band can enclose readings in another.
    before, _ = _verify(((3, 1, -1), 0, (3,), (1,), (0,)))
    src = tuple(32-2*i for i in range(32))
    report32, stats = _verify((src, 0, (224,), (2,), (0,)))
    assert report32[0] == (32, 14) and stats[2].turns == 1 and stats[2].jumps >= 2
    for size in range(6):
        for src in product((-1, 0, 1), repeat=size):
            _verify((src, 0, (-1, 0, 0, 2), (1, 3, 2, 4), (3, 0, 1, 3, 2)))
    for n, x, d in product((8, 9, 17, 24, 49), range(-12, 13), range(-3, 4)):
        src = tuple(x + i*d for i in range(n))
        pivot = sum(src[:8])
        cuts = tuple(sorted((-8, 0, 8, pivot, pivot-1, pivot)))
        _verify((src, 0, cuts, (1, 2, 4, 1, 8, 2), (0, 5, 3, 0, 4)))
    _verify(((10**40,)*64, -1, (), (), ()))
    rng = Random(4087)
    for _ in range(48):
        src = []
        for _ in range(7):
            x, d = rng.randrange(-17, 18), rng.randrange(-3, 4)
            src.extend(x+i*d for i in range(rng.randrange(1, 41)))
        cuts = tuple(sorted(rng.randrange(-100, 101) for _ in range(12)))
        rates = tuple(rng.randrange(1, 7) for _ in cuts)
        order = tuple(rng.randrange(12) for _ in range(rng.randrange(21)))
        _verify((tuple(src), rng.randrange(-20, 21), cuts, rates, order))
    trap = (1, -1)*12 + (1,)*2024
    _, (bucket, jump, auto) = _verify((trap, 0, (0, 1024), (2, 3), (1, 0, 1)))
    print("noisy prefix, bucket/forced/auto updates", bucket.updates, jump.updates, auto.updates)
    assert auto.declined and jump.updates < auto.updates
    assert before == ((3, 1), (10, 1), ((0,), (1,), (0,)))

    def project(rows, nodes, sinks):
        return ((), (), tuple(tuple(r[q] for q in sinks) for r in rows)), None

    for size in range(4):
        for order in product(range(3), repeat=size):
            rows = ((2, 4, 6), (7, 8, 9))
            assert share_sinks(project, rows, (), order) == project(rows, (), order)


def main(run=None, details=False):
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    _check()
    retained = []
    methods = ("direct", "memo", "fixed", "jump", "force")
    print("seed kind      bucket/auto limits   updates    tests    roots   posts   templates")
    for seed, kind in product((137, 991), ("steps", "curves", "rapid", "noise")):
        data = workload(seed, kind)
        expected, stats = _verify(data)
        b, _, a = stats
        print(f"{seed}  {kind:6}  {b.comparisons:8}/{a.comparisons:<8} "
              f"{b.updates:4}/{a.updates:<4} {a.tests:7} {a.roots:8} {a.posts:7} {a.templates:8}")
        if details:
            for name, w in zip(("bucket", "jump", "auto"), stats):
                print(" ", name, w)
        if run is not None:
            graph = _graph(*data)
            calls = []
            for method in methods:
                result, w = run(*graph, method)
                assert result == expected, (seed, kind, method)
                assert w.scalar + w.hits + w.jumped + w.fixed == len(graph[0])*len(graph[1])
                assert w.outputs == len(graph[0])*len(graph[2])
                if method == "jump":
                    retained.append((result, seed, kind))
                calls.append(w.scalar+w.probes)
                if details:
                    print("  original", method, w)
            print("  original calls", *methods, "=", *calls)
        retained.append((report(*data)[0], seed, kind))
    for result, seed, kind in retained:
        assert result == oracle(*workload(seed, kind))
    if run is not None:
        _fanout(run, details)
    print("All ordered rows, final states, charges and saved results matched.")


if __name__ == "__main__":
    args = [s for s in sys.argv[1:] if s != "--details"]
    verbose = "--details" in sys.argv
    if not args:
        main(details=verbose)
    else:
        target = Path(args[0]).resolve()
        if len(args) != 1 or target.name != "experiment.py" or not target.is_file():
            raise SystemExit(__doc__)
        sys.path.insert(0, str(target.parent))
        from experiment import run
        sys.path.pop(0)
        main(run, verbose)
