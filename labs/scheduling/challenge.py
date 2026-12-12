"""Faster dispatch with exact fit decisions and an optional makespan solver."""
from bisect import bisect_right
from heapq import heappop, heappush
from itertools import accumulate, chain, islice, permutations
from operator import or_
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from . import dispatch as d
else:
    import dispatch as d


def exclusive(jobs, limits):
    """Can every job force a gap of max(duration, window) before any other?"""
    if len(jobs) < 2 or limits.seats == limits.inflight == 1:
        return True
    a, b = jobs[:2]
    if (a.seats + b.seats <= min(limits.seats, limits.inflight)
            and a.work + b.work <= limits.work):
        return False
    by_seat = sorted(jobs, key=lambda j: j.seats)
    w = limits.window_ms
    # In each duration class, sweep the compatible seat prefix once.
    # Retain two cheapest partners so a query can exclude itself.
    for kind, cap in ((-1, limits.seats), (1, limits.inflight),
                      (0, min(limits.seats, limits.inflight))):
        end = 0
        lo = second = (limits.work + 1, -1)
        for i in range(len(jobs) - 1, -1, -1):
            j = by_seat[i]
            if (j.duration_ms > w) - (j.duration_ms < w) != kind:
                continue
            while end < len(jobs) and by_seat[end].seats + j.seats <= cap:
                pair = (by_seat[end].work, end)
                if pair < lo:
                    lo, second = pair, lo
                elif pair < second:
                    second = pair
                end += 1
            work, index = second if lo[1] == i else lo
            if index >= 0 and (kind == 1 or work + j.work <= limits.work):
                return False
    return True


def prepare(jobs, limits):
    """Validate once and retain the release order for repeated planning."""
    rows = sorted(d._inventory(jobs, limits).values(), key=lambda j: j.arrival_ms)
    return rows, limits, exclusive(rows, limits)


def choose(rows, w, prefix=False):
    """Pick the last index. The prefix baseline stores every prefix finish."""
    times = [] if prefix else None
    t = 0
    for j in rows:
        if prefix:
            times.append(t)
        t = max(t, j.arrival_ms) + max(w, j.duration_ms)
    best = t + 1
    last = len(rows) - 1
    tail = remaining = 0
    for i in range(last, -1, -1):
        if tail + 1 >= best or best == t - w + 1:
            break
        j = rows[i]
        gap = max(w, j.duration_ms)
        if prefix:
            start = max(j.arrival_ms, times[i] + remaining, tail)
        else:
            start = max(t - gap, tail)
        if start + j.duration_ms < best:
            best, last = start + j.duration_ms, i
        remaining += gap
        tail = max(tail, j.arrival_ms + remaining)
    return last


def eager(rows, w, rank):
    """Fixed release order breaks priority ties. A gap clears all resources."""
    ready, runs = [], []
    i = t = 0
    while ready or i < len(rows):
        if not ready:
            t = max(t, rows[i].arrival_ms)
        while i < len(rows) and rows[i].arrival_ms <= t:
            heappush(ready, (rank(rows[i]), i))
            i += 1
        j = rows[heappop(ready)[1]]
        runs.append(d.Run(j, t, t + j.duration_ms))
        t += max(w, j.duration_ms)
    return runs


def light_groups(rows, lim):
    """Sufficient test for zero waits. Charge each overlapping group at once."""
    clear = seats = work = 0
    cap = min(lim.seats, lim.inflight)
    for j in rows:
        if j.arrival_ms >= clear:
            seats = work = 0
        seats += j.seats
        work += j.work
        if seats > cap or work > lim.work:
            return False
        clear = max(clear, j.arrival_ms + max(j.duration_ms, lim.window_ms))
    return True


class Masks:
    """Index released jobs by rank. Higher bits have higher priority."""

    def __init__(self, rows, rank, limits):
        self.order = sorted(range(len(rows)), key=lambda i: rank(rows[i]))[::-1]
        self.place = [0] * len(rows)
        work, seats = {}, {}
        for k, i in enumerate(self.order):
            self.place[i] = k
            bit, j = 1 << k, rows[i]
            work[j.work] = work.get(j.work, 0) | bit
            seats[j.seats] = seats.get(j.seats, 0) | bit
        self.costs, self.sizes = sorted(work), sorted(seats)
        self.work = list(accumulate((work[x] for x in self.costs), or_, initial=0))
        self.seats = list(accumulate((seats[x] for x in self.sizes), or_, initial=0))
        self.active = 0

    def set_cost(self, i, work):
        # The event engine releases each index once. Demands are immutable.
        self.active |= 1 << self.place[i]

    def take(self, seats, work):
        available = (self.active & self.work[bisect_right(self.costs, work)]
                     & self.seats[bisect_right(self.sizes, seats)])
        if available:
            k = available.bit_length() - 1
            self.active ^= 1 << k
            return self.order[k]
        return None


def fast_fit(plan):
    """Preserve every start, finish and tie break of the four-policy fit."""
    rows, lim, ok = plan
    if not ok and light_groups(rows, lim):
        return [d.Run(j, j.arrival_ms, j.arrival_ms + j.duration_ms) for j in rows]
    index = None
    if not ok and 64 <= len(rows) <= 4096:
        if len({j.work for j in rows}) + len({j.seats for j in rows}) <= 512:
            index = Masks
    best = score = None
    for policy, rank in d._policies(lim).items():
        if not ok:
            runs = d._schedule(rows, lim, rank, index)
        elif policy == "first":
            runs = schedule(plan, "direct")
        else:
            runs = eager(rows, lim.window_ms, rank)
        if policy == "first" and all(r.start_ms == r.job.arrival_ms for r in runs):
            return runs  # Earliest possible completion and zero wait for all.
        if ok and score is not None and runs[-1].end_ms > score[0]:
            continue
        value = d._objective(runs)
        if score is None or value < score:
            best, score = runs, value
    return best


def schedule(plan, mode="tail"):
    """On exclusive traces use tail/prefix for optimal span or direct for FIFO.

    Fast mode and all nonexclusive traces use a policy identical to fit.
    """
    rows, limits, ok = plan
    if mode not in ("direct", "prefix", "tail", "fast"):
        raise ValueError("unknown mode")
    if mode == "fast" or not ok:
        return fast_fit(plan)
    w = limits.window_ms
    if mode != "direct":
        i = choose(rows, w, mode == "prefix")
        if i != len(rows) - 1:
            rows = chain(islice(rows, i), islice(rows, i + 1, None), (rows[i],))
    t = 0
    runs = []
    for j in rows:
        t = max(t, j.arrival_ms)
        runs.append(d.Run(j, t, t + j.duration_ms))
        t += max(w, j.duration_ms)
    return runs


def finish(runs):
    return max((r.end_ms for r in runs), default=0)


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def checks():
    rng = Random(89321)
    accepted = orders = 0
    for trial in range(180):
        w = rng.randint(1, 6)
        lim = d.Limits(w, rng.randint(6, 10), 12, rng.randint(6, 10))
        hi = min(lim.seats, lim.inflight)
        lo = 5 if trial % 4 == 1 else 1
        jobs = [d.Job(i, rng.randrange(13), rng.randint(1, 9), rng.randrange(13),
                      rng.randint(lo, hi)) for i in range(rng.randint(2, 5))]
        if trial == 0:  # equality blocked by different constraints per partner
            w, lim = 5, d.Limits(5, 10, 10, 6)
            jobs = [d.Job("s", 0, 2, 10), d.Job(1, 1, 7, 1, 6), d.Job("e", 0, 5, 1, 2)]
        elif trial <= 2:
            jobs = jobs[:trial-1]
        plan = prepare(jobs, lim)
        # Try every integer start gap smaller than the proposed one.
        clash = any((gap >= a.duration_ms or a.seats + b.seats <= lim.inflight)
                    and (gap >= w or (a.seats + b.seats <= lim.seats
                                     and a.work + b.work <= lim.work))
                    for a, b in permutations(jobs, 2)
                    for gap in range(max(w, a.duration_ms)))
        require(plan[2] == (not clash), ("gap", trial))
        result = schedule(plan)
        d.validate(jobs, lim, result)
        fit = d.simulate(jobs, lim, "fit")
        require(fast_fit(plan) == fit, ("policy", trial))
        if clash:
            require(result == fit, ("fallback", trial))
            continue
        accepted += 1
        best = None
        for order in permutations(jobs):
            # With the gap independently certified, exhaust all job orders.
            orders += 1
            ready = end = 0
            for j in order:
                start = max(ready, j.arrival_ms)
                end = start + j.duration_ms
                ready = max(end, start + w)
            best = end if best is None else min(end, best)
        require(finish(result) == best and result == schedule(plan, "prefix"), trial)
        require(d.lower_bound_ms(jobs, lim) <= best - min(
            (j.arrival_ms for j in jobs), default=0), ("bound", trial))
    for n in (63, 64, 511, 512):
        # One seat class adds one to the number of distinct thresholds.
        lim = d.Limits(8, 6, 1024, 4)
        jobs = [d.Job(i, i % 4, 1 + i % 13, i) for i in range(n)]
        require(fast_fit(prepare(jobs, lim)) == d.simulate(jobs, lim, "fit"), ("mask", n))
    lim = d.Limits(1000, 1, 1, 1)
    jobs = [d.Job("sample", 0, 1, 1), d.Job("flush", 1, 1000, 1)]
    result = schedule(prepare(jobs, lim))
    d.validate(jobs, lim, result)
    require(finish(result) == 1002 and all(finish(d.simulate(jobs, lim, p)) == 2000
            for p in ("first", "short", "heavy", "long", "fit", "fifo")), "waiting")
    print(f"180 traces, {accepted} exclusive, {orders} orders. Two jobs took 2000 vs 1002 simulated ms")


def workloads(n=1536):
    rng = Random(20487)
    # Known durations and releases. All work and seat values are integral.
    single = d.Limits(25, 1, 100, 1)
    yield "instrument", [d.Job(i, rng.randrange(10*n), rng.randint(1, 60),
                                rng.randrange(101)) for i in range(n)], single
    jobs = [d.Job(i, rng.randrange(8*n), rng.randint(25, 60), rng.randint(90, 480), 32)
            if i % 3 else d.Job(i, rng.randrange(8*n), rng.randint(1, 24),
                                rng.randint(930, 1000), rng.randint(1, 4)) for i in range(n)]
    yield "reservations", jobs, d.Limits(25, 64, 1000, 32)
    yield "sparse", [d.Job(i, 100*i, rng.randint(1, 60), 1) for i in range(n)], single
    yield "light pool", [d.Job(i, 30*(i//4), rng.randint(1, 18), rng.randint(1, 20))
                         for i in range(n)], d.Limits(10, 6, 100, 6)
    pooled = [d.Job(i, rng.randrange(3*n), rng.randint(2, 24),
                    rng.randint(2, 40), rng.randint(1, 2)) for i in range(n)]
    yield "shared", pooled, d.Limits(10, 6, 70, 4)
    # The two screens fail only after processing most of this trace.
    late = [d.Job(i, 30 * i, 5, 35000 + i) for i in range(n - 1)]
    late.append(d.Job(n - 1, 30 * (n - 2), 13, 35000 + n))
    yield "late clash", late, d.Limits(10, 5, 65536, 5)


def bench():
    rng = Random(55907)
    for name, jobs, lim in workloads():
        plan = prepare(jobs, lim)
        tests = {"setup": lambda: prepare(jobs, lim),
                 "FIFO": lambda: d.simulate(jobs, lim, "fifo"),
                 "fit": lambda: d.simulate(jobs, lim, "fit"),
                 "FIFO*": lambda: d._schedule(plan[0], lim, None),
                 "fit*": lambda: min((d._schedule(plan[0], lim, rank)
                                      for rank in d._policies(lim).values()), key=d._objective)}
        modes = ("fast", "direct", "prefix", "tail") if plan[2] else ("fast",)
        for mode in modes:
            tests[mode] = lambda m=mode: schedule(prepare(jobs, lim), m)
            tests[mode + "*"] = lambda m=mode: schedule(plan, m)
        reference = {key: f() for key, f in tests.items()}
        for key, runs in reference.items():
            if key != "setup":
                d.validate(jobs, lim, runs)
        require(reference["fast"] == reference["fit"], name)
        for mode in ("fit", "FIFO", *modes):
            require(reference[mode] == reference[mode + "*"], (name, mode))
        if plan[2]:
            require(reference["direct"] == reference["FIFO"], name)
            require(reference["prefix"] == reference["tail"], name)
            require(finish(reference["tail"]) <= finish(reference["fit"]), name)
        times = {key: [] for key in tests}
        for _ in range(5):
            keys = list(tests)
            rng.shuffle(keys)
            for key in keys:
                start = process_time_ns()
                out = tests[key]()
                times[key].append((process_time_ns() - start) / 1e6)
                require(out == reference[key], (name, key))
                del out
        print(f"\n{name}   n={len(jobs)}   exclusive={plan[2]}   "
              f"setup={median(times['setup']):.3f} CPU ms")
        print("method      cold ms   reuse ms   simulated span ms")
        for key in ("FIFO", "fit", *modes):
            span = finish(reference[key]) - plan[0][0].arrival_ms
            warm = f"{median(times[key+'*']):.3f}"
            print(f"{key:10} {median(times[key]):8.3f}  {warm:>9}  {span:>18}")


if __name__ == "__main__":
    checks()
    bench()
