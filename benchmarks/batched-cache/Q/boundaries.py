"""Offline coalescing of adjacent request lists under an LRU boundary rule."""
from collections import OrderedDict
from fractions import Fraction
from itertools import accumulate
from math import inf
from typing import NamedTuple


class Plan(NamedTuple):
    ends: tuple[int, ...]           # Exclusive batch indices of the chosen groups.
    calls: int                      # Minimum evaluations after grouping.
    split_calls: int                # Minimum evaluations with all original cuts.
    distinct: int                   # Minimum evaluations with no cuts.
    merge_savings: tuple[int, ...]  # Remove just this cut from the original split.
    cut_penalty: tuple[int, ...]    # Keep just this cut in an unrestricted run.


class Harm(NamedTuple):
    extra_calls: int
    ratio: Fraction | None


def _positive(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive plain integer")


def sharp_limits(requests, max_entries, max_requests):
    """Worst additive and multiplicative harm among cold streams of this length."""
    _positive(max_entries, "max_entries")
    _positive(max_requests, "max_requests")
    if type(requests) is not int or requests < 0:
        raise ValueError("requests must be a nonnegative plain integer")
    n, k, limit = requests, max_entries, max_requests
    if n <= k:
        return Harm(0, Fraction(1) if n else None)
    whole, remainder = divmod(n - k, limit)
    blocks = whole + bool(remainder)
    ratio = max(Fraction(k + whole * limit, k + whole), Fraction(n, k + blocks))
    return Harm(n - k - blocks, ratio)


# A node stores the sum of signed differences, the cheapest eligible
# prefix sum, the number of prior groups, and the winning start index.
# An expired position still contributes its difference to later scores.
_EMPTY = (0, inf, 0, 0)


def _join(left, right):
    best = min(left[1:], (left[0] + right[1], right[2], right[3]))
    return (left[0] + right[0], *best)


class _Starts:
    """Prefix minima of a difference array, growing by powers of two."""

    def __init__(self):
        self.size = 1
        self.tree = [_EMPTY, (0, 0, 0, 0)]  # Start before the first batch.

    def _grow(self):
        n = self.size
        self.size = 2 * n
        self.tree = [_EMPTY] * (2 * n) + self.tree[n:] + [_EMPTY] * n
        for i in range(self.size - 1, 0, -1):
            self.tree[i] = _join(self.tree[2 * i], self.tree[2 * i + 1])

    def _set(self, index, value):
        i = self.size + index
        self.tree[i] = value
        while i > 1:
            i //= 2
            self.tree[i] = _join(self.tree[2 * i], self.tree[2 * i + 1])

    def expire(self, index):
        delta = self.tree[self.size + index][0]
        self._set(index, (delta, inf, 0, 0))

    def charge_suffix(self, index, amount):
        # Adding to every score from index onward changes one difference.
        delta, best, groups, start = self.tree[self.size + index]
        self._set(index, (delta + amount, best + amount, groups, start))

    def finish(self, stop):
        # The newly opened group starts with no intervals to pay for.
        last, cost, groups, start = self.tree[1]
        if stop == self.size:
            self._grow()
        delta = cost - last
        self._set(stop, (delta, delta, groups + 1, stop))
        return cost, start


def plan(batches, max_entries, max_requests):
    """Read request lists once and return the optimal offline coarsening.

    A group must contain whole adjacent lists and at most max_requests IDs,
    including duplicates. Minimize calls first and group count second.
    This planner never evaluates requests or stores any evaluator results.
    """
    _positive(max_entries, "max_entries")
    _positive(max_requests, "max_requests")
    resident = OrderedDict()
    evicted = {}  # Absent ID -> batch number of its last eviction.
    starts = _Starts()
    prefix = [0]
    parent = [0]
    crossing = [0]
    savings = []
    first = extra = intervals = 0

    for j, batch in enumerate(batches, 1):
        if type(batch) is not list:
            raise TypeError("each batch must be a plain list")
        if len(batch) > max_requests:
            raise ValueError(f"batch {j} exceeds the group size limit")
        prefix.append(prefix[-1] + len(batch))
        while prefix[-1] - prefix[first] > max_requests:
            starts.expire(first)
            first += 1

        # An ordinary eviction in batch e followed by reuse in batch j
        # creates a single charge if any cut e through j-1 survives.
        events = {}
        for key in batch:
            if type(key) is not str:
                raise TypeError("each request ID must be a plain string")
            if key in resident:
                resident.move_to_end(key)
                continue
            e = evicted.pop(key, 0)
            if 0 < e < j:
                events[e] = events.get(e, 0) + 1
            if len(resident) == max_entries:
                old, _ = resident.popitem(last=False)
                evicted[old] = j
            resident[key] = None

        crossing.append(0)
        if j > 1:
            savings.append(events.get(j - 1, 0))
        for e, count in events.items():
            starts.charge_suffix(e, count)
            crossing[e] += count
            crossing[j] -= count
            intervals += count
        extra, start = starts.finish(j)
        parent.append(start)

    stops = []
    end = len(parent) - 1
    while end:
        stops.append(end)
        end = parent[end]
    distinct = len(resident) + len(evicted)
    return Plan(tuple(reversed(stops)), distinct + extra, distinct + intervals,
                distinct, tuple(savings), tuple(accumulate(crossing[1:-1])))
