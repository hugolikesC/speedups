"""Memoize comparison traces for a single immutable decision problem."""

from bisect import bisect_left, bisect_right
from collections import deque

_LIMIT = 128
_ACTIVE = 112
_MAX = (1 << 63) - 1


class _Trace:
    """A probe becomes a cache entry once its solver call completes."""

    __slots__ = ("x", "lo", "hi", "used", "answer")

    def __init__(self, x):
        self.x = x
        self.lo = 0
        self.hi = _MAX
        self.used = False

    def __lt__(self, n):
        if self.x < n:
            if n <= self.hi:
                self.hi = n - 1
            return True
        if n > self.lo:
            self.lo = n
        return False

    def __le__(self, n):
        if self.x <= n:
            if n < self.hi:
                self.hi = n
            return True
        if n >= self.lo:
            self.lo = n + 1
        return False

    def __gt__(self, n):
        if self.x > n:
            if n >= self.lo:
                self.lo = n + 1
            return True
        if n < self.hi:
            self.hi = n
        return False

    def __ge__(self, n):
        if self.x >= n:
            if n > self.lo:
                self.lo = n
            return True
        if n <= self.hi:
            self.hi = n - 1
        return False

    def __eq__(self, n):
        if self.x == n:
            self.lo = self.hi = self.x
            return True
        # A hole splits the domain. Keep the side containing this probe.
        if self.x < n:
            if n <= self.hi:
                self.hi = n - 1
        elif n >= self.lo:
            self.lo = n + 1
        return False

    def __ne__(self, n):
        return not self.__eq__(n)


def make(solve):
    """Return a bounded, online cache for the comparison-only solve contract."""
    points = {}
    starts = []
    ranges = []
    recent = None
    fresh_points = deque()
    fresh_ranges = deque()
    active = deque()
    pressure = 0

    def victim(incoming):
        nonlocal pressure
        # Decay old popularity even if an entirely new working set has no hits.
        pressure = (pressure + 1) % 8
        if not pressure and active:
            item = active.popleft()
            if not item.used:
                return item
            item.used = False
            active.append(item)

        while True:
            # Split unproven capacity fairly. A single class can use all of it.
            if len(fresh_points) == len(fresh_ranges):
                queue = incoming
            elif len(fresh_points) > len(fresh_ranges):
                queue = fresh_points
            else:
                queue = fresh_ranges
            item = queue.popleft()
            if not item.used:
                return item

            # Promote a reused entry only when it would otherwise be lost.
            if len(active) == _ACTIVE:
                while active[0].used:
                    active[0].used = False
                    active.rotate(-1)
                old = active.popleft()
                active.append(item)
                return old
            active.append(item)

    def query(x):
        nonlocal recent
        entry = recent
        if entry is not None and entry.lo <= x <= entry.hi:
            entry.used = True
            return entry.answer
        if points:
            entry = points.get(x)
            if entry is not None:
                entry.used = True
                return entry.answer
        if starts:
            i = bisect_right(starts, x) - 1
            if i >= 0 and x <= ranges[i].hi:
                recent = entry = ranges[i]
                entry.used = True
                return entry.answer

        entry = _Trace(x)
        entry.answer = solve(entry)
        incoming = fresh_points if entry.lo == entry.hi else fresh_ranges
        if len(points) + len(ranges) == _LIMIT:
            old = victim(incoming)
            if old.lo == old.hi:
                del points[old.lo]
            else:
                i = bisect_left(starts, old.lo)
                starts.pop(i)
                ranges.pop(i)
                if recent is old:
                    recent = None

        incoming.append(entry)
        if incoming is fresh_points:
            points[x] = entry
        else:
            i = bisect_left(starts, entry.lo)
            starts.insert(i, entry.lo)
            ranges.insert(i, entry)
            recent = entry
        return entry.answer

    return query
