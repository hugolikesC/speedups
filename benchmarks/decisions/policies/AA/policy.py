"""Online reuse for a pure comparison procedure of one integer setting."""

from bisect import bisect_left, bisect_right, insort
from collections import OrderedDict

_LIMIT = 1 << 63
_CAPACITY = 128
_HOLES = 4
_BURST = 16
_MAX_SKIP = 31


class _Trace:
    __slots__ = ("x", "lo", "stop", "holes")

    def __init__(self, x):
        self.x = x
        self.lo = 0
        self.stop = _LIMIT
        self.holes = None

    def __lt__(self, bound):
        if self.x < bound:
            if bound < self.stop:
                self.stop = bound
            return True
        if bound > self.lo:
            self.lo = bound
        return False

    def __ge__(self, bound):
        return not self.__lt__(bound)

    def __gt__(self, bound):
        if self.x > bound:
            if bound >= self.lo:
                self.lo = bound + 1
            return True
        if bound < self.stop:
            self.stop = bound + 1
        return False

    def __le__(self, bound):
        return not self.__gt__(bound)

    def __eq__(self, bound):
        if self.x == bound:
            self.lo = self.x
            self.stop = self.x + 1
            return True
        if self.lo <= bound < self.stop:
            holes = self.holes
            if holes is None:
                self.holes = {bound}
            elif len(holes) < _HOLES:
                holes.add(bound)
            elif bound not in holes:
                # Keep the side containing the actual query on overflow.
                if bound < self.x:
                    self.lo = bound + 1
                else:
                    self.stop = bound
        return False

    def __ne__(self, bound):
        return not self.__eq__(bound)

    def pieces(self):
        lo = self.lo
        if self.holes:
            for point in sorted(self.holes):
                if lo <= point < self.stop:
                    if lo < point:
                        yield lo, point
                    lo = point + 1
        if lo < self.stop:
            yield lo, self.stop


def make(solve):
    """Create a bounded, independent callable for one immutable dataset."""
    cache = OrderedDict()  # start -> (start, exclusive end, opaque reply)
    wide = []              # sorted starts of intervals wider than one point
    spare = {}             # exact direct replies in otherwise unused slots
    last = (0, 0, None)
    budget = _BURST
    gap = 0
    skipped = set()        # only argument integers since the last probe

    def run(x):
        nonlocal last, budget, gap

        if last[0] <= x < last[1]:
            hit = last
        else:
            hit = cache.get(x)
            if hit is None and wide:
                pos = bisect_right(wide, x)
                if pos:
                    candidate = cache[wide[pos - 1]]
                    if x < candidate[1]:
                        hit = candidate
            if hit is not None:
                cache.move_to_end(hit[0])
                last = hit

        if hit is not None or (spare and x in spare):
            if gap:
                gap = 0
                skipped.clear()
            budget = _BURST
            return hit[2] if hit is not None else spare[x]

        # During a drought still use all old entries. Resume probing early
        # on an exact repeat, even if the skipped call left no cached reply.
        if gap and len(skipped) < gap and x not in skipped:
            skipped.add(x)
            reply = solve(x)
            if len(cache) + len(spare) < _CAPACITY:
                spare[x] = reply
            return reply

        trace = _Trace(x)
        reply = solve(trace)
        if gap:
            # A different argument can be evidence of reuse too.
            if any(trace.lo <= y < trace.stop and
                   (not trace.holes or y not in trace.holes) for y in skipped):
                budget = _BURST
                gap = 0
            elif gap == _MAX_SKIP:
                # Avoid sampling the same position in every 32-call group.
                gap -= 1
            else:
                gap = min(_MAX_SKIP, 2 * gap + 1)
            skipped.clear()
        else:
            budget -= 1
            if not budget:
                gap = 1

        # Components of two valid traces coincide or are disjoint. Parts of
        # a previous trace can survive eviction of the part containing x.
        for lo, stop in trace.pieces():
            if lo in cache:
                continue
            if len(cache) + len(spare) == _CAPACITY:
                if spare:
                    spare.popitem()
                else:
                    start, old = cache.popitem(last=False)
                    if old[1] > start + 1:
                        wide.pop(bisect_left(wide, start))
            entry = (lo, stop, reply)
            cache[lo] = entry
            if stop > lo + 1:
                insort(wide, lo)
            if lo <= x < stop:
                last = entry
        if trace.holes:
            cache.move_to_end(last[0])
        return reply

    return run
