"""Bounded comparison-trace reuse for a changing nonnegative integer."""

from bisect import bisect_left, bisect_right
from collections import OrderedDict


class _Probe:
    __slots__ = ("x", "lo", "hi")

    def __init__(self, x):
        self.x, self.lo, self.hi = x, 0, 1 << 63

    def __lt__(self, k):
        if self.x < k:
            if k < self.hi:
                self.hi = k
            return True
        if k > self.lo:
            self.lo = k
        return False

    def __le__(self, k):
        if self.x <= k:
            if k < self.hi:
                self.hi = k + 1
            return True
        if k >= self.lo:
            self.lo = k + 1
        return False

    def __ge__(self, k):
        if self.x >= k:
            if k > self.lo:
                self.lo = k
            return True
        if k < self.hi:
            self.hi = k
        return False

    def __gt__(self, k):
        if self.x > k:
            if k >= self.lo:
                self.lo = k + 1
            return True
        if k < self.hi:
            self.hi = k + 1
        return False

    def __eq__(self, k):
        if self.x == k:
            self.lo, self.hi = k, k + 1
            return True
        # The complement of a point can have two pieces. Keep our side.
        if k < self.x:
            if k >= self.lo:
                self.lo = k + 1
        elif k < self.hi:
            self.hi = k
        return False

    def __ne__(self, k):
        return not self.__eq__(k)


def make(solve):
    """Bind a fresh online cache to one fixed, pure comparison procedure."""
    starts = []
    entries = {}
    trials, protected = OrderedDict(), OrderedDict()

    def touch(key):
        if key in trials:
            del trials[key]
            if len(protected) == 96:
                old, _ = protected.popitem(last=False)
                trials[old] = None
            protected[key] = None
        else:
            protected.move_to_end(key)

    # Nonnegative keys denote exact points. A negative key encodes the
    # start of a nonsingleton interval. Only the latter need sorting.
    lo = hi = origin = 0
    answer = last_key = None
    promoted = False
    direction = travel = dry = 0

    def apply(x):
        nonlocal lo, hi, origin, answer, last_key, promoted, direction, travel, dry
        if lo <= x < hi:
            if not promoted:
                touch(last_key)
                promoted = True
            if x != origin:
                dry = 0
            return answer

        # Count departures from the current interval. Motion inside one
        # plateau is already covered and need not affect the direction.
        if hi:
            step = -1 if x < lo else 1
            if step != direction:
                if travel >= 3 and dry > 4:
                    dry = 4
                direction, travel = step, 1
            elif travel < 3:
                travel += 1

        key = x
        entry = entries.get(x)
        if entry is None and starts:
            i = bisect_right(starts, x) - 1
            if i >= 0:
                key = ~starts[i]
                band = entries[key]
                if x < band[1]:
                    entry = band
        if entry is not None:
            touch(key)
            lo, hi, origin, answer = entry
            if x != origin:
                dry = 0
            promoted = True
            last_key = key
            return answer

        if dry < 6:
            probe = _Probe(x)
            result = solve(probe)
            left, right = probe.lo, probe.hi
        else:
            result = solve(x)
            left, right = x, x + 1
        dry += 1
        if dry == 17:
            dry = 5  # One probe per twelve further misses during a dry spell.

        if len(entries) == 128:
            victim, _ = trials.popitem(last=False)
            del entries[victim]
            if victim < 0:
                starts.pop(bisect_left(starts, ~victim))
        if right == left + 1:
            key = x
        else:
            key = ~left
            starts.insert(bisect_left(starts, left), left)
        trials[key] = None
        entries[key] = left, right, x, result
        lo, hi, origin, answer = left, right, x, result
        last_key, promoted = key, False
        return result

    return apply
