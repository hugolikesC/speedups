"""Evaluation counts and independently checkable work bounds for batched LRU.

This module counts calls. It never invokes an evaluator or reads a later batch.
Boundary tuples run from least to most recently used. Points are one-based.
"""

from collections import OrderedDict
from dataclasses import dataclass
from itertools import accumulate


@dataclass(frozen=True)
class Work:
    direct: int
    lru: int
    compulsory: int
    scratch: int

    @property
    def compulsory_saved(self) -> int:
        """Evaluations saved relative to ordinary LRU."""
        return self.lru - self.compulsory

    @property
    def scratch_saved(self) -> int:
        """Evaluations saved relative to ordinary LRU."""
        return self.lru - self.scratch


@dataclass(frozen=True)
class Frame:
    work: Work
    end: tuple[str, ...]
    width: int
    points: tuple[int, ...]


def _capacity(k):
    if type(k) is not int or k < 1:
        raise ValueError("max_entries must be a positive plain integer")


def _initial(start, k):
    _capacity(k)
    start = tuple(start)
    if (len(start) > k or any(type(q) is not str for q in start)
            or len(set(start)) != len(start)):
        raise ValueError("start must contain at most K distinct string IDs")
    return start


def _lru(requests, k, start):
    residents = OrderedDict.fromkeys(start)
    misses = 0
    for q in requests:
        if q in residents:
            residents.move_to_end(q)
        else:
            misses += 1
            if len(residents) == k:
                residents.popitem(last=False)
            residents[q] = None
    return misses, tuple(residents)


def _farthest(requests, k, start):
    """Compulsory admission. Evict the last next use, with oldest first on ties."""
    n = len(requests)
    never = n + 1
    following = [never] * n
    first = {}
    for i in range(n - 1, -1, -1):
        q = requests[i]
        following[i] = first.get(q, never)
        first[q] = i + 1

    # Dict insertion order tracks recency. max returns the first equal maximum.
    residents = {q: first.get(q, never) for q in start}
    misses = 0
    drops = []
    for i, q in enumerate(requests, 1):
        if q in residents:
            del residents[q]
        else:
            misses += 1
            if len(residents) == k:
                victim = max(residents, key=residents.__getitem__)
                stop = residents.pop(victim)
                if stop != never:
                    drops.append((i, stop))
        residents[q] = following[i - 1]

    # Each dropped gap contains its eviction time. The nearest later point
    # hits that same open gap exactly when the point precedes the next use.
    points = []
    next_point = never
    for i, stop in reversed(drops):
        if next_point >= stop:
            points.append(i)
            next_point = i
    return misses, tuple(residents), tuple(reversed(points))


def _profile(requests, start, points):
    """Count first misses and open gaps using only the request history."""
    previous = dict.fromkeys(start, 0)
    change = [0] * (len(requests) + 1)
    scratch = covered = last_point = 0
    for i, q in enumerate(requests, 1):
        left = previous.get(q)
        if left is None:
            scratch += 1
        else:
            # The gap (left, i) covers integer positions left+1 through i-1.
            change[left + 1] += 1
            change[i] -= 1
            if left < last_point:
                covered += 1
        previous[q] = i
        if i in points:
            last_point = i
    width = 1 + max(accumulate(change)) if requests else 0
    return scratch, covered, width


def lower_bound(requests, max_entries, points, start=()):
    """Verify a compulsory lower bound from any set of request positions.

    The calculation is independent of the eviction policy. Repeated points
    count once. An empty set gives the full-scratch optimum.
    """
    start = _initial(start, max_entries)
    cuts = tuple(points)
    if any(type(i) is not int or not 1 <= i <= len(requests) for i in cuts):
        raise ValueError("points must be one-based request positions")
    cuts = set(cuts)
    scratch, covered, _ = _profile(requests, start, cuts)
    return scratch + max(0, covered - (max_entries - 1) * len(cuts))


def frame(requests, max_entries, start=()):
    """Measure one batch from a specified ordinary LRU boundary."""
    start = _initial(start, max_entries)
    lru, end = _lru(requests, max_entries, start)
    forced, final, points = _farthest(requests, max_entries, start)
    scratch, covered, width = _profile(requests, start, set(points))
    if final != end:
        raise AssertionError("compulsory policy violated the LRU boundary")
    if forced != scratch + covered - (max_entries - 1) * len(points):
        raise AssertionError("work and lower-bound certificate disagree")
    if not scratch <= forced <= lru <= len(requests):
        raise AssertionError("invalid ordering of work counts")
    if (scratch == forced) != (width <= max_entries):
        raise AssertionError("inconsistent capacity threshold")
    return Frame(Work(len(requests), lru, forced, scratch), end, width, points)


def analyze(batches, max_entries):
    """Yield one immutable certificate per batch, starting cold."""
    _capacity(max_entries)
    start = ()
    for requests in batches:
        proof = frame(requests, max_entries, start)
        start = proof.end
        del requests
        yield proof


def totals(batches, max_entries):
    """Sum the four evaluation counts over one forward-only cold run."""
    direct = lru = forced = scratch = 0
    for proof in analyze(batches, max_entries):
        work = proof.work
        direct += work.direct
        lru += work.lru
        forced += work.compulsory
        scratch += work.scratch
    return Work(direct, lru, forced, scratch)
