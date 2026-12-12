"""Offline two-resource packing with an exact first-fit sweep.

Jobs need positive integers for work and size. Bins also cap job count.
Different lanes are packed separately. Jobs in the same lane are ordered
by descending maximum resource fraction, with ties in input order.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right, insort
from dataclasses import dataclass
from heapq import heappop, heappush
from typing import Iterable


@dataclass(frozen=True, slots=True)
class Item:
    id: str | int
    work: int
    size: int
    lane: str = ""


@dataclass(frozen=True, slots=True)
class Caps:
    work: int
    size: int
    count: int


METHODS = ("sweep", "scan", "next", "best", "auto", "balanced")


def _positive(x: int) -> bool:
    return type(x) is int and x > 0


def _group(jobs: Iterable[Item], caps: Caps) -> dict[str, list[Item]]:
    if not isinstance(caps, Caps) or not all(
            _positive(x) for x in (caps.work, caps.size, caps.count)):
        raise ValueError("limits must be positive integers")
    seen = set()
    groups = {}
    for job in jobs:
        if not isinstance(job, Item):
            raise ValueError("expected an Item")
        key = job.id
        if type(key) is not int and (type(key) is not str or not key):
            raise ValueError("IDs must be integers or nonempty strings")
        if key in seen:
            raise ValueError(f"duplicate job ID {key!r}")
        if type(job.lane) is not str:
            raise ValueError("lane must be a string")
        if not _positive(job.work) or not _positive(job.size):
            raise ValueError(f"job {key!r} needs positive integer weights")
        if job.work > caps.work or job.size > caps.size:
            raise ValueError(f"job {key!r} cannot fit in an empty bin")
        seen.add(key)
        groups.setdefault(job.lane, []).append(job)
    return groups


class _MaxTree:
    """Leftmost bin whose active secondary residual meets a threshold."""
    __slots__ = ("base", "tree")

    def __init__(self, n: int):
        self.base = 1 << (n - 1).bit_length()
        self.tree = [0] * (2 * self.base)

    def set(self, index: int, value: int):
        tree = self.tree
        i = self.base + index
        while tree[i] != value:
            tree[i] = value
            if i == 1:
                break
            sibling = tree[i ^ 1]
            if sibling > value:
                value = sibling
            i >>= 1

    def first(self, need: int) -> int:
        tree, base = self.tree, self.base
        if tree[1] < need:
            return -1
        i = 1
        while i < base:
            i <<= 1
            if tree[i] < need:
                i += 1
        return i - base


class _Sweep:
    """The primary thresholds queried on this index never increase."""
    __slots__ = ("gate", "waiting", "active", "primary", "other")

    def __init__(self, n, maximum, primary, other):
        self.gate = maximum + 1
        self.waiting = []
        self.active = _MaxTree(n)
        self.primary = primary
        self.other = other

    def update(self, i: int):
        remaining = self.primary[i]
        if remaining >= self.gate:
            self.active.set(i, self.other[i])
        else:
            self.active.set(i, 0)
            if remaining:
                heappush(self.waiting, (-remaining, i))

    def find(self, amount: int, secondary: int) -> int:
        if amount > self.gate:
            raise RuntimeError("primary order is not monotone")
        self.gate = amount
        pending = self.waiting
        while pending and -pending[0][0] >= amount:
            neg, i = heappop(pending)
            # Updates through the opposite sweep may have reduced this bin.
            # Positive weights make old entries distinguishable by residual.
            if self.primary[i] == -neg:
                self.active.set(i, self.other[i])
        return self.active.first(secondary)


def _scalar(jobs, limit, count, work_first):
    """Single dominant resource. The other inequality is redundant."""
    batches, left, waiting, ready = [], [], [], []
    for job in jobs:
        amount = job.work if work_first else job.size
        while waiting and -waiting[0][0] >= amount:
            heappush(ready, heappop(waiting)[1])
        if ready:
            i = ready[0]
        else:
            i = len(batches)
            batches.append([])
            left.append(limit)
            ready.append(i)
        batches[i].append(job)
        left[i] -= amount
        if len(batches[i]) == count or not left[i]:
            heappop(ready)
        elif left[i] < amount:
            heappop(ready)
            heappush(waiting, (-left[i], i))
    return batches


def _sweep(jobs, caps):
    a, b, count = caps.work, caps.size, caps.count
    if all(j.work * b >= j.size * a for j in jobs):
        return _scalar(jobs, a, count, True)
    if all(j.work * b <= j.size * a for j in jobs):
        return _scalar(jobs, b, count, False)
    batches, work, size = [], [], []
    by_work = _Sweep(len(jobs), a, work, size)
    by_size = _Sweep(len(jobs), b, size, work)
    for job in jobs:
        if job.work * b >= job.size * a:
            i = by_work.find(job.work, job.size)
        else:
            i = by_size.find(job.size, job.work)
        if i < 0:
            i = len(batches)
            batches.append([])
            work.append(a)
            size.append(b)
        batches[i].append(job)
        work[i] -= job.work
        size[i] -= job.size
        if len(batches[i]) == count or not work[i] or not size[i]:
            work[i] = size[i] = 0
        by_work.update(i)
        by_size.update(i)
    return batches


def _scan(jobs, caps):
    """Direct first-fit reference, omitting permanently full bins."""
    bins, free = [], {}
    for job in jobs:
        for i, (x, y) in free.items():
            if x >= job.work and y >= job.size:
                break
        else:
            i, x, y = len(bins), caps.work, caps.size
            bins.append([])
        bins[i].append(job)
        x -= job.work
        y -= job.size
        if len(bins[i]) < caps.count and x and y:
            free[i] = (x, y)
        else:
            free.pop(i, None)
    return bins


def _best(jobs, caps):
    """Dual sorted lists, best remaining dominant weight then other weight."""
    bins, by_work, by_size = [], [], []
    for job in jobs:
        if job.work*caps.size >= job.size*caps.work:
            free, reverse = by_work, by_size
            a, b = job.work, job.size
            capacity_a, capacity_b = caps.work, caps.size
        else:
            free, reverse = by_size, by_work
            a, b = job.size, job.work
            capacity_a, capacity_b = caps.size, caps.work
        pos = bisect_left(free, (a, b))
        while pos < len(free) and free[pos][1] < b:
            # Jump over long groups of equal primary residuals. Scan
            # isolated failures directly instead of repeating a search.
            if pos + 4 < len(free) and free[pos+4][0] == free[pos][0]:
                pos = bisect_left(free, (free[pos][0], b), pos+1)
            else:
                pos += 1
        if pos == len(free):
            x, y, i = capacity_a, capacity_b, len(bins)
            bins.append([])
        else:
            x, y, i = free.pop(pos)
            reverse.pop(bisect_left(reverse, (y, x, i)))
        bins[i].append(job)
        x -= a
        y -= b
        if len(bins[i]) < caps.count and x and y:
            insort(free, (x, y, i))
            insort(reverse, (y, x, i))
    return bins


def _prefix_masks(table):
    keys = sorted(table)
    prefix = [0]
    for value in keys:
        prefix.append(prefix[-1] | table.pop(value))
    return keys, prefix


def _masks(jobs, caps):
    """Fill one bin at a time, choosing the earliest feasible pending job.

    A skipped job cannot become eligible as this bin fills. Completing
    each bin in turn therefore reproduces first fit on the same job order.
    Higher bits encode earlier jobs, so bit_length selects the next one.
    """
    by_work, by_size = {}, {}
    for i, job in enumerate(reversed(jobs)):
        bit = 1 << i
        by_work[job.work] = by_work.get(job.work, 0) | bit
        by_size[job.size] = by_size.get(job.size, 0) | bit
    weights, left = _prefix_masks(by_work)
    sizes, right = _prefix_masks(by_size)
    active = (1 << len(jobs)) - 1
    result = []
    while active:
        x, y = caps.work, caps.size
        i = active.bit_length() - 1
        batch = []
        while i >= 0:
            job = jobs[-i-1]
            active ^= 1 << i
            batch.append(job)
            x -= job.work
            y -= job.size
            if len(batch) == caps.count or x < weights[0] or y < sizes[0]:
                break
            matches = active & left[bisect_right(weights, x)] & right[bisect_right(sizes, y)]
            i = matches.bit_length() - 1
        result.append(batch)
    return result


def _few_runs(jobs, caps):
    """Bulk placement for at most 16 consecutive equal-weight runs."""
    ends = []
    start = jobs[0]
    for i, job in enumerate(jobs):
        if job.work != start.work or job.size != start.size:
            ends.append(i)
            if len(ends) >= 16:
                return None
            start = job
    ends.append(len(jobs))
    bins, residual = [], []
    pos = 0
    for end in ends:
        a, b = jobs[pos].work, jobs[pos].size
        for i, (x, y) in enumerate(residual):
            count = min(end-pos, x//a, y//b, caps.count-len(bins[i]))
            if count:
                bins[i].extend(jobs[pos:pos+count])
                residual[i] = (x-a*count, y-b*count)
                pos += count
                if pos == end:
                    break
        per_new = min(caps.work//a, caps.size//b, caps.count)
        while pos < end:
            count = min(per_new, end-pos)
            bins.append(jobs[pos:pos+count])
            residual.append((caps.work-a*count, caps.size-b*count))
            pos += count
    return bins


def _auto(jobs, caps):
    n = len(jobs)
    if n < 96:
        return _scan(jobs, caps)
    if all(j.work*caps.count <= caps.work and j.size*caps.count <= caps.size for j in jobs):
        return [jobs[i:i+caps.count] for i in range(0, n, caps.count)]
    grouped = _few_runs(jobs, caps)
    if grouped is not None:
        return grouped
    if n <= 16384:
        if all(j.work*caps.size >= j.size*caps.work for j in jobs):
            return _scalar(jobs, caps.work, caps.count, True)
        if all(j.size*caps.work >= j.work*caps.size for j in jobs):
            return _scalar(jobs, caps.size, caps.count, False)
        # Bound both the number of bits touched per operation and the
        # total logical mask payload. Python object overhead is additional.
        distinct = len({j.work for j in jobs}) + len({j.size for j in jobs})
        if n * distinct <= 32_000_000:
            return _masks(jobs, caps)
    return _sweep(jobs, caps)


def _balanced(jobs, caps):
    """Try to attain the volume lower bound by cyclic distribution first."""
    n = len(jobs)
    k = max((n+caps.count-1)//caps.count,
            (sum(j.work for j in jobs)+caps.work-1)//caps.work,
            (sum(j.size for j in jobs)+caps.size-1)//caps.size)
    # Each column has at most ceil(n/k) jobs, which respects the count cap.
    batches = []
    for offset in range(k):
        column = jobs[offset::k]
        if (sum(j.work for j in column) > caps.work or
                sum(j.size for j in column) > caps.size):
            return _auto(jobs, caps)
        batches.append(column)
    return batches


def _next(jobs, caps):
    bins = []
    x = y = 0
    for job in jobs:
        if x < job.work or y < job.size or len(bins[-1]) >= caps.count:
            bins.append([])
            x, y = caps.work, caps.size
        bins[-1].append(job)
        x -= job.work
        y -= job.size
    return bins


def pack(jobs: Iterable[Item], caps: Caps, *, method: str = "auto") -> list[list[Item]]:
    """Pack a finite iterable and return batches of the original Item objects.

    The two-resource sweep exactly matches 'scan'. 'auto' uses the same rule
    with size-dependent indexes. 'best' and 'next' use different placements.
    'next' retains the original within-lane order. No method promises minimum
    bin count for arbitrary inputs. 'balanced' first tries equal strides at
    a volume lower bound, then falls back to 'auto' when those do not fit.
    A lane's batches stay contiguous in first-seen lane order.
    """
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}")
    answer = []
    for group in _group(jobs, caps).values():
        if method == "next":
            answer.extend(_next(group, caps))
            continue
        w, s = caps.work, caps.size
        group.sort(key=lambda j: max(j.work*s, j.size*w), reverse=True)
        if method == "balanced":
            result = _balanced(group, caps)
        elif method == "auto":
            result = _auto(group, caps)
        elif method == "scan":
            result = _scan(group, caps)
        elif method == "best":
            result = _best(group, caps)
        else:
            result = _sweep(group, caps)
        answer.extend(result)
    return answer


def validate(jobs: Iterable[Item], caps: Caps, batches: Iterable[Iterable[Item]]) -> None:
    """Check original ID, both weights, lane, exact coverage and every cap."""
    pending = {job.id: job for group in _group(jobs, caps).values() for job in group}
    for batch in batches:
        used = volume = count = 0
        lane = None
        for job in batch:
            if (not isinstance(job, Item) or type(job.id) not in (str, int) or
                    not _positive(job.work) or not _positive(job.size) or
                    type(job.lane) is not str or pending.pop(job.id, None) != job):
                raise ValueError("foreign, altered or repeated job")
            if lane is None:
                lane = job.lane
            if job.lane != lane:
                raise ValueError("mixed lanes")
            used += job.work
            volume += job.size
            count += 1
        if not count or count > caps.count or used > caps.work or volume > caps.size:
            raise ValueError("empty or overfull batch")
    if pending:
        raise ValueError("missing jobs")
