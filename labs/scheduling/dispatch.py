"""Deterministic offline scheduling of indivisible jobs with rolling quotas.

Time is integer milliseconds. At its start, a job charges its full seat and
work counts to the rolling window. The window at t is (t - window_ms, t].
Each job occupies its seats throughout [start, end). Durations are inputs.

FIFO waits for the oldest released job. Policies first, heavy, long and short
skip blocked jobs and dispatch until nothing currently fits. Policy fit runs
those four schedules offline and selects by completion time, p95 wait and
seat-weighted total wait. It has advance knowledge of the finite trace.
A caller wanting a guarantee against slowdown on that trace can compare
metrics for both fit and FIFO.

For n jobs and q distinct seat counts, a skipping pass uses O(n) space
and O(n min(q,sqrt(n)) log(n+1)) time. At most 3n distinct wake times and
n admissions are needed. FIFO, the independent checker and the lower bound
each take O(n log(n+1)) time.
"""

from bisect import bisect_right
from collections import defaultdict, deque
from dataclasses import dataclass
from heapq import heappop, heappush
from math import isqrt
from typing import Iterable


def _integer(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


@dataclass(frozen=True, slots=True)
class Job:
    """One atomic job. Work is the aggregate over all its seats."""

    id: str | int
    arrival_ms: int
    duration_ms: int
    work: int
    seats: int = 1

    def __post_init__(self):
        if type(self.id) not in (str, int) or self.id == "":
            raise ValueError("job id must be a non-empty string or integer")
        _integer(self.arrival_ms, "arrival_ms")
        _integer(self.duration_ms, "duration_ms", 1)
        _integer(self.work, "work")
        _integer(self.seats, "seats", 1)


@dataclass(frozen=True, slots=True)
class Limits:
    window_ms: int
    seats: int
    work: int
    inflight: int

    def __post_init__(self):
        _integer(self.window_ms, "window_ms", 1)
        _integer(self.seats, "seats", 1)
        _integer(self.work, "work")
        _integer(self.inflight, "inflight", 1)


@dataclass(frozen=True, slots=True)
class Run:
    job: Job
    start_ms: int
    end_ms: int


def _inventory(jobs, limits):
    if not isinstance(limits, Limits):
        raise ValueError("expected Limits")
    by_id = {}
    for j in jobs:
        if not isinstance(j, Job):
            raise ValueError("expected Job")
        if j.id in by_id:
            raise ValueError(f"duplicate job id {j.id!r}")
        if j.seats > min(limits.seats, limits.inflight) or j.work > limits.work:
            raise ValueError(f"job {j.id!r} exceeds capacity even on an idle system")
        by_id[j.id] = j
    return by_id


class _Index:
    """Released jobs store their work at a leaf. Other leaves hold infinity."""

    def __init__(self, jobs, ranks, limits):
        self.keys = [(ranks(j), i) for i, j in enumerate(jobs)]
        self.absent = limits.work + 1
        self.leaves = [None] * len(jobs)

    def _tree(self, order):
        width = 1 << (len(order) - 1).bit_length()
        tree = [self.absent] * (2 * width)
        for offset, i in enumerate(order):
            self.leaves[i] = (tree, width + offset)
        return tree

    def set_cost(self, i, work):
        tree, p = self.leaves[i]
        tree[p] = work
        while p > 1:
            p //= 2
            new = min(tree[2*p], tree[2*p+1])
            if tree[p] == new:
                break
            tree[p] = new

    @staticmethod
    def _first(tree, work):
        # Precondition tree[1] <= work. Each child minimum decides exactly
        # whether that subtree contains a fitting leaf.
        p = 1
        width = len(tree) // 2
        while p < width:
            p *= 2
            if tree[p] > work:
                p += 1
        return p-width


class _Rows(_Index):
    """One minimum-work tree per seat size over fixed priority ranks."""

    def __init__(self, jobs, ranks, limits):
        super().__init__(jobs, ranks, limits)
        groups = defaultdict(list)
        for i in sorted(range(len(jobs)), key=self.keys.__getitem__):
            groups[jobs[i].seats].append(i)
        self.rows = [(c, ids, self._tree(ids)) for c, ids in sorted(groups.items())]

    def take(self, seats, work):
        candidate = None
        for cost, order, tree in self.rows:
            if cost > seats:
                break
            if tree[1] <= work:
                i = order[0] if len(order) == 1 else order[self._first(tree, work)]
                if candidate is None or self.keys[i] < self.keys[candidate]:
                    candidate = i
        if candidate is not None:
            self.set_cost(candidate, self.absent)
        return candidate


class _Blocks(_Index):
    """High-cardinality index with one seat-ordered tree per priority block."""

    def __init__(self, jobs, ranks, limits):
        super().__init__(jobs, ranks, limits)
        by_rank = sorted(range(len(jobs)), key=self.keys.__getitem__)
        self.seats = [j.seats for j in jobs]
        size = 1 + isqrt(len(jobs) - 1)
        self.blocks = []
        for start in range(0, len(jobs), size):
            rank = by_rank[start:start+size]
            by_seat = sorted(rank, key=self.seats.__getitem__)
            self.blocks.append((rank, by_seat, self._tree(by_seat)))

    def take(self, seats, work):
        for rank, by_seat, tree in self.blocks:
            if tree[1] > work:
                continue
            # Among work-feasible leaves the leftmost uses the fewest seats.
            # If it fits, the first such block contains the global winner.
            if self.seats[by_seat[self._first(tree, work)]] > seats:
                continue
            for i in rank:
                _, p = self.leaves[i]
                if self.seats[i] <= seats and tree[p] <= work:
                    self.set_cost(i, self.absent)
                    return i
            raise AssertionError("feasible block had no feasible job")
        return None


def _index_type(jobs):
    # Keep the smaller representation for a few rows. Above the crossover,
    # square blocks bound both the number of probes and the final scan.
    q = len({j.seats for j in jobs})
    return _Blocks if q > max(32, 1 + isqrt(len(jobs) - 1)) else _Rows


def _policies(limits):
    return {
        "first": lambda j: 0,
        "heavy": lambda j: -(j.work * limits.seats + j.seats * limits.work),
        "long": lambda j: -j.duration_ms,
        "short": lambda j: j.duration_ms,
    }


def _schedule(jobs, limits, order, index=None):
    if not jobs:
        return []
    rows = None if order is None else (index or _index_type(jobs))(jobs, order, limits)
    fifo = deque()
    expiries = deque()
    finishes = []
    charged_seats = charged_work = active = 0
    now = jobs[0].arrival_ms
    runs = []
    arrived = 0
    while len(runs) < len(jobs):
        # All changes freeing resources at a timestamp precede every start.
        while expiries and expiries[0][0] <= now:
            _, r, t = expiries.popleft()
            charged_seats -= r
            charged_work -= t
        while finishes and finishes[0][0] <= now:
            active -= heappop(finishes)[1]
        while arrived < len(jobs) and jobs[arrived].arrival_ms <= now:
            if rows is None:
                fifo.append(arrived)
            else:
                rows.set_cost(arrived, jobs[arrived].work)
            arrived += 1

        while arrived > len(runs):
            seats = min(limits.inflight - active, limits.seats - charged_seats)
            budget = limits.work - charged_work
            if seats == 0:
                break
            if rows is None:
                head = jobs[fifo[0]]
                if head.seats > seats or head.work > budget:
                    break
                i = fifo.popleft()
            else:
                i = rows.take(seats, budget)
                if i is None:
                    break
            job = jobs[i]
            end = now + job.duration_ms
            runs.append(Run(job, now, end))
            expiries.append((now + limits.window_ms, job.seats, job.work))
            heappush(finishes, (end, job.seats))
            charged_seats += job.seats
            charged_work += job.work
            active += job.seats

        if len(runs) == len(jobs):
            break
        events = []
        if arrived < len(jobs):
            events.append(jobs[arrived].arrival_ms)
        if arrived > len(runs):
            if expiries:
                events.append(expiries[0][0])
            if finishes:
                events.append(finishes[0][0])
        # An empty queue wakes at the next release. A blocked job must
        # eventually fit after all charges and seats expire.
        now = min(events)
    return runs


def _rank(sorted_values, percent):
    if not sorted_values:
        return 0
    return sorted_values[(percent * len(sorted_values) - 1) // 100]


def _objective(runs):
    waits = sorted(r.start_ms - r.job.arrival_ms for r in runs)
    return (
        max((r.end_ms for r in runs), default=0),
        _rank(waits, 95),
        sum((r.start_ms - r.job.arrival_ms) * r.job.seats for r in runs),
    )


def simulate(jobs: Iterable[Job], limits: Limits, policy: str = "fit") -> list[Run]:
    """Return starts in dispatch order. Equal priorities use arrival then input order."""
    ordered = sorted(_inventory(jobs, limits).values(), key=lambda j: j.arrival_ms)
    choices = _policies(limits)
    if policy == "fifo":
        return _schedule(ordered, limits, None)
    if policy == "fit":
        candidates = (_schedule(ordered, limits, order) for order in choices.values())
        return min(candidates, key=_objective)
    if policy not in choices:
        raise ValueError(f"unknown policy {policy!r}")
    return _schedule(ordered, limits, choices[policy])


def validate(jobs: Iterable[Job], limits: Limits, runs: Iterable[Run]) -> None:
    """Independently check a complete schedule in any order, raising ValueError.

    For each start time, use prefix sums and binary search on the fixed start
    list. Rolling totals can only increase there. At ties include *all* starts.
    For concurrency use a separate signed endpoint sweep with half-open runs.
    """
    expected = _inventory(jobs, limits)
    starts = []
    delta = defaultdict(int)
    for run in runs:
        if not isinstance(run, Run) or not isinstance(run.job, Job):
            raise ValueError("expected Run with a Job")
        job = run.job
        if expected.pop(job.id, None) != job:
            raise ValueError(f"unknown, changed or duplicate job {job.id!r}")
        _integer(run.start_ms, "start_ms")
        _integer(run.end_ms, "end_ms")
        if run.start_ms < job.arrival_ms or run.end_ms - run.start_ms != job.duration_ms:
            raise ValueError(f"bad timing for {job.id!r}")
        starts.append((run.start_ms, job.seats, job.work))
        delta[run.start_ms] += job.seats
        delta[run.end_ms] -= job.seats
    if expected:
        raise ValueError(f"{len(expected)} job(s) missing")

    times, seats, work = [], [0], [0]
    for time, r, t in sorted(starts):
        times.append(time)
        seats.append(seats[-1] + r)
        work.append(work[-1] + t)
    for time in sorted(set(times)):
        lo = bisect_right(times, time - limits.window_ms)
        hi = bisect_right(times, time)
        if seats[hi] - seats[lo] > limits.seats:
            raise ValueError(f"seat quota exceeded at {time} ms")
        if work[hi] - work[lo] > limits.work:
            raise ValueError(f"work quota exceeded at {time} ms")
    active = 0
    for time, change in sorted(delta.items()):
        active += change
        if not 0 <= active <= limits.inflight:
            raise ValueError(f"in-flight cap exceeded at {time} ms")


def lower_bound_ms(jobs: Iterable[Job], limits: Limits) -> int:
    """Lower bound on optimal makespan, including schedules that wait.

    For a set released no earlier than a, with durations at least d, a need
    for b rolling windows forces a completion at or after a+(b-1)*window+d.
    Indeed, partition starts into [a+i*window, a+(i+1)*window). Each such
    interval respects both rolling caps. Independently, simultaneous
    occupancy bounds total seat-time. Four sorted scans test these bounds
    on subsets defined by release, duration, work size and seat demand.
    """
    items = list(_inventory(jobs, limits).values())
    if not items:
        return 0
    origin = min(j.arrival_ms for j in items)
    end = origin
    for field in ("arrival_ms", "duration_ms", "work", "seats"):
        ordered = sorted(items, key=lambda j: getattr(j, field), reverse=True)
        a, d = ordered[0].arrival_ms, ordered[0].duration_ms
        work = seats = time = area = 0
        for i, j in enumerate(ordered):
            a, d = min(a, j.arrival_ms), min(d, j.duration_ms)
            work += j.work
            seats += j.seats
            time += j.duration_ms
            area += j.seats * j.duration_ms
            windows_before_last = (seats - 1) // limits.seats
            if work:
                windows_before_last = max(windows_before_last, (work - 1) // limits.work)
            # Among jobs of size >= x, at most floor(cap/x) fit together.
            if field == "work" and j.work:
                windows_before_last = max(windows_before_last, i // (limits.work // j.work))
            if field == "seats":
                windows_before_last = max(windows_before_last, i // (limits.seats // j.seats))
                concurrent = limits.inflight // j.seats
                end = max(end, a + (time + concurrent - 1) // concurrent)
            end = max(end, j.arrival_ms + j.duration_ms,
                      a + (area + limits.inflight - 1) // limits.inflight,
                      a + windows_before_last * limits.window_ms + d)
    return end - origin


def _ratio(numerator, denominator):
    """Keep rates numeric even if the quotient exceeds the float range."""
    if not denominator:
        return 0.0
    try:
        return numerator / denominator
    except OverflowError:
        # At this magnitude one float step already exceeds any fraction
        # of a unit. Round the exact ratio to the nearest integer instead.
        from fractions import Fraction
        return round(Fraction(numerator, denominator))


def metrics(runs: Iterable[Run]) -> dict:
    """Nearest-rank tails per job, duration from first release, weighted rates.

    Rates and means use floats, or nearest integers on float overflow.
    Counts, individual times and bounds always retain integer arithmetic.
    """
    runs = list(runs)
    span = (max(r.end_ms for r in runs) - min(r.job.arrival_ms for r in runs)) if runs else 0
    jobs = len(runs)
    seats = sum(r.job.seats for r in runs)
    work = sum(r.job.work for r in runs)
    seat_ms = sum(r.job.seats * r.job.duration_ms for r in runs)
    weighted_wait = sum((r.start_ms - r.job.arrival_ms) * r.job.seats for r in runs)
    result = {
        "makespan_ms": span,
        "jobs": jobs, "seats": seats, "work": work,
        "jobs_per_s": _ratio(jobs * 1000, span),
        "seats_per_s": _ratio(seats * 1000, span),
        "work_per_s": _ratio(work * 1000, span),
        "mean_inflight": _ratio(seat_ms, span),
        "mean_seat_wait_ms": _ratio(weighted_wait, seats),
    }
    for name, values in (
        ("wait", sorted(r.start_ms - r.job.arrival_ms for r in runs)),
        ("latency", sorted(r.end_ms - r.job.arrival_ms for r in runs)),
    ):
        for p in (50, 95, 99):
            result[f"p{p}_{name}_ms"] = _rank(values, p)
        result[f"max_{name}_ms"] = values[-1] if values else 0
    return result
