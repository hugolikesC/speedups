"""Reuse comparison decisions over contiguous integer intervals."""
from bisect import bisect_left, bisect_right
from collections import OrderedDict, deque

_CAPACITY = 128
_PROTECTED = 112
_MAX = (1 << 63) - 1


class _Trace:
    """Collect the connected component of this setting's comparison trace."""

    __slots__ = ("x", "lo", "hi")

    def __init__(self, x):
        self.x = x
        self.lo = 0
        self.hi = _MAX

    def __lt__(self, k):
        if self.x < k:
            if k <= self.hi:
                self.hi = k - 1
            return True
        if k > self.lo:
            self.lo = k
        return False

    def __le__(self, k):
        if self.x <= k:
            if k < self.hi:
                self.hi = k
            return True
        if k >= self.lo:
            self.lo = k + 1
        return False

    def __ge__(self, k):
        return not self.__lt__(k)

    def __gt__(self, k):
        return not self.__le__(k)

    def __eq__(self, k):
        x = self.x
        if x == k:
            self.lo = self.hi = x
            return True
        # Excluding a point leaves two sides. Keep the one containing x.
        if x < k:
            if k <= self.hi:
                self.hi = k - 1
        elif k >= self.lo:
            self.lo = k + 1
        return False

    def __ne__(self, k):
        return not self.__eq__(k)


class _Entry:
    __slots__ = ("lo", "hi", "answer", "used")

    def __init__(self, lo, hi, answer, used):
        self.lo = lo
        self.hi = hi
        self.answer = answer
        self.used = used


def make(solve):
    """Wrap a pure comparison-only solver for one online query stream."""
    starts, entries = [], []
    recent, protected = deque(), deque()
    ghosts = OrderedDict()  # Evicted lower endpoints only.
    last = _Entry(1, 0, None, False)  # Empty interval.

    def evict():
        # Classify recent entries lazily. A revived interval already has
        # evidence of reuse even if its new copy has not had a hit yet.
        while recent[0].used and len(protected) < _PROTECTED:
            protected.append(recent.popleft())
        victim = recent.popleft()
        if victim.used:
            incumbent = protected.popleft()
            if incumbent.used:
                # One second chance. A hit can renew it after this turn.
                incumbent.used = False
                protected.append(incumbent)
            else:
                protected.append(victim)
                victim = incumbent
        i = bisect_left(starts, victim.lo)
        starts.pop(i)
        entries.pop(i)
        ghosts[victim.lo] = None
        if len(ghosts) > _CAPACITY:
            ghosts.popitem(last=False)
        return i

    def query(x):
        nonlocal last
        if last.lo <= x <= last.hi:
            last.used = True
            return last.answer

        i = bisect_right(starts, x) - 1
        if i >= 0 and x <= entries[i].hi:
            last = entries[i]
            last.used = True
            return last.answer

        trace = _Trace(x)
        answer = solve(trace)
        lo, hi = trace.lo, trace.hi
        returning = lo in ghosts
        if returning:
            del ghosts[lo]
        # A miss can only fill the gap between two disjoint intervals.
        i += 1
        if len(starts) == _CAPACITY:
            removed = evict()
            if removed < i:
                i -= 1
        last = _Entry(lo, hi, answer, returning)
        starts.insert(i, lo)
        entries.insert(i, last)
        recent.append(last)
        return answer

    return query
