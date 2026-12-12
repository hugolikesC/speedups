"""Schedule exact existence tests over the same numbered blocks.

The ascending scan competes with any number of shortlists or full orders.
No callbacks run while planning. See BOUNDS.md for the optimal work ratio.
"""
from dataclasses import dataclass, field
from fractions import Fraction
from types import MappingProxyType


@dataclass(frozen=True, slots=True)
class Schedule:
    """Reusable, disjoint half-open block ranges and their work guarantee."""

    ranges: tuple
    factor: Fraction

    def __call__(self, test):
        """Does any block match? test(lo, hi) must answer exactly on [lo, hi)."""
        for lo, hi in self.ranges:
            if test(lo, hi):
                return True
        return False


def _distinct(n, order):
    seen = set()
    for i in order:
        if type(i) is not int or not 0 <= i < n:
            raise ValueError("expected an integer block ID in range(n)")
        if i not in seen:
            seen.add(i)
            yield i


def _promotions(n, priorities):
    # At rank r the ascending order has already covered the first r blocks.
    # Remember only recommendations that can arrive sooner.
    due = {}
    for order in priorities:
        for rank, i in enumerate(_distinct(n, order), 1):
            if rank < due.get(i, i + 1):
                due[i] = rank
    return due


def _dense(n, due):
    # With many promotions, one flat rank vector is cheaper than a sparse
    # insertion and removal map. Stable sorting keeps ID order within ties.
    ranks = list(range(1, n + 1))
    for block, rank in due.items():
        ranks[block] = rank
    runs = []
    lo = end = 0
    num = den = 1
    for used, i in enumerate(sorted(range(n), key=ranks.__getitem__), 1):
        if i != end:
            runs.append((lo, end))
            lo = i
        end = i + 1
        if used * den > num * ranks[i]:
            num, den = used, ranks[i]
    runs.append((lo, end))
    return tuple(runs), Fraction(num, den)


def _merge(n, due):
    if due and len(due) * 3 >= n:
        return _dense(n, due)
    # A promotion inserts one block at its earliest rank and removes its
    # later appearance in the ascending scan. Ties use increasing block ID.
    events = {}
    for block in sorted(due):
        events.setdefault(due[block], []).append(block)
        events.setdefault(block + 1, [])

    runs = []
    assigned = 0

    def add(lo, hi):
        nonlocal assigned
        if lo < hi:
            assigned += hi - lo
            if runs and runs[-1][1] == lo:
                runs[-1] = (runs[-1][0], hi)
            else:
                runs.append((lo, hi))

    first = 0
    num = den = 1
    for rank in sorted(events):
        add(first, rank - 1 if rank - 1 in due else rank)
        for i in events[rank]:
            add(i, i + 1)
        # assigned is the size of the union of all rank-prefixes here.
        if assigned * den > num * rank:
            num, den = assigned, rank
        first = rank
    add(first, n)
    return tuple(runs), Fraction(num, den)


def _pack(runs, due, num, den, used=0, skip=0):
    for run in runs:
        lo, stop = run
        if used >= skip and stop == lo + 1:
            used += 1
            yield run
            continue
        if used < skip:
            count = min(stop - lo, skip - used)
            lo += count
            used += count
        while lo < stop:
            # Charge the entire batch even if its first block matches.
            rank = due.get(lo, lo + 1)
            end = min(stop, lo + (num * rank // den) - used)
            if end <= lo:
                raise ValueError("unattainable batch limit")
            yield lo, end
            used += end - lo
            lo = end


def _gaps(start, stop, ahead):
    for i in sorted(ahead):
        if start < i:
            yield start, i
        start = i + 1
    if start < stop:
        yield start, stop


def online(n, test, *priorities):
    """One-shot search with lazy priority inputs and no compilation.

    Follow raw ranks, breaking ties by input order. Skip stale proposals
    without advancing a lane twice. Once all hints finish, batch the gaps.
    Only recommendations actually consumed are validated.
    """
    if type(n) is not int or n < 0:
        raise ValueError("expected a nonnegative integer block count")
    if not n:
        return False
    active = [_distinct(n, row) for row in priorities]
    ahead = set()
    num = den = 1
    for i in range(n):
        rank = i + 1
        if i in ahead:
            ahead.remove(i)
        elif test(i, rank):
            return True
        if rank + len(ahead) == n:
            return False
        live = []
        for lane in active:
            j = next(lane, None)
            if j is None:
                continue
            live.append(lane)
            if j > i and j not in ahead:
                if test(j, j + 1):
                    return True
                ahead.add(j)
                if rank + len(ahead) == n:
                    return False
        active = live
        used = rank + len(ahead)
        if used * den > rank * num:
            num, den = used, rank
        if not active:
            # Future layers can only remove promotions, so the peak ratio
            # is final and we may pack the remaining unvisited intervals.
            for lo, hi in _pack(_gaps(rank, n, ahead), {}, num, den, used):
                if test(lo, hi):
                    return True
            return False
    return False


@dataclass(frozen=True, slots=True, init=False, eq=False)
class Plan:
    """Merge a natural scan with arbitrary finite iterables of block IDs.

    An order keeps the first mention of each ID and ends with every omitted
    ID in ascending order. The natural scan always participates. Ranks start
    at one and IDs start at zero. Only promoted IDs require persistent space.
    """

    n: int
    k: int
    optimum: Fraction
    _runs: tuple = field(repr=False)
    _due: object = field(repr=False)

    def __init__(self, n, *priorities):
        if type(n) is not int or n < 0:
            raise ValueError("expected a nonnegative integer block count")
        due = _promotions(n, priorities)
        runs, optimum = _merge(n, due)
        object.__setattr__(self, "n", n)
        object.__setattr__(self, "k", 1 + len(priorities))
        object.__setattr__(self, "_due", MappingProxyType(due))
        object.__setattr__(self, "_runs", runs)
        object.__setattr__(self, "optimum", optimum)

    def blocks(self):
        """Yield unique IDs in increasing order of their best solo rank."""
        for lo, hi in self._runs:
            yield from range(lo, hi)

    def _batches(self, factor, skip=0):
        return _pack(self._runs, self._due, factor.numerator, factor.denominator,
                     skip=skip)

    def ranges(self, factor=None):
        """Stream the largest safe contiguous batches in this block order.

        The default gives the optimal deterministic worst-case ratio.
        An explicit integer or Fraction at least that large allows slack.
        """
        if factor is None:
            factor = self.optimum
        elif type(factor) not in (int, Fraction) or factor < self.optimum:
            raise ValueError("factor must be an integer or Fraction >= optimum")
        return self._batches(factor)

    def prepare(self, factor=None):
        """Materialize the ranges once for multiple independent inputs."""
        spans = tuple(self.ranges(factor))
        return Schedule(spans, self.optimum if factor is None else Fraction(factor))

    def search(self, test, factor=None):
        """Search immediately, generating ranges only as needed."""
        for lo, hi in self.ranges(factor):
            if test(lo, hi):
                return True
        return False
