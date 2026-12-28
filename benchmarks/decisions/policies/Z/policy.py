"""Online reuse for pure decisions made by comparing one integer with constants."""

from bisect import bisect_left, bisect_right
from collections import deque


_LIMIT = 128
_MAXIMUM = (1 << 63) - 1


class _Trace:
    """Intersect the connected pieces of the observed comparisons containing x."""

    __slots__ = ("x", "lo", "hi")

    def __init__(self, x):
        self.x = x
        self.lo = 0
        self.hi = _MAXIMUM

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

    def __gt__(self, k):
        return not self.__le__(k)

    def __ge__(self, k):
        return not self.__lt__(k)

    def __eq__(self, k):
        if self.x == k:
            self.lo = self.hi = self.x
            return True
        if self.x < k:
            if k <= self.hi:
                self.hi = k - 1
        elif k >= self.lo:
            self.lo = k + 1
        return False

    def __ne__(self, k):
        return not self.__eq__(k)


class _Entry:
    __slots__ = ("lo", "hi", "answer", "unused_sample", "recent")

    def __init__(self, lo, hi, answer, unused_sample):
        self.lo = lo
        self.hi = hi
        self.answer = answer
        self.unused_sample = unused_sample
        self.recent = False


def make(solve):
    """Build a fresh cache for one stream and one fixed decision procedure."""
    return _engine(solve, _Trace)


def _engine(solve, new_trace):
    # Tests can count trace construction without inspecting solver arguments.
    points = {}
    starts = []
    bands = []
    queue = deque()
    hot = _Entry(1, 0, None, None)  # Empty until the first answer.

    # Track miss spacing and the span of a recently observed interval.
    previous = -1
    last_gap = span = dry = skipped = 0

    def query(x):
        nonlocal hot, previous, last_gap, span, dry, skipped

        if hot.lo <= x <= hot.hi:
            if hot.recent and hot.unused_sample is None:
                return hot.answer
            entry = hot
        else:
            entry = None
            if starts:
                i = bisect_right(starts, x) - 1
                if i >= 0 and x <= bands[i].hi:
                    entry = bands[i]
            if entry is None:
                entry = points.get(x)

        if entry is not None:
            hot = entry
            entry.recent = True
            # Give one credit per band for a hit away from its sample.
            if entry.unused_sample is not None and x != entry.unused_sample:
                entry.unused_sample = None
                dry = 0
                span = entry.hi - entry.lo
            return entry.answer

        gap = abs(x - previous)
        # Probe initially, after a sharp contraction, and periodically.
        # Wider intervals relative to steps justify a longer trial and
        # more frequent resampling in a run of unsuccessful probes.
        trace = (dry < 4 or skipped >= 31 or gap <= (last_gap >> 6)
                 or (gap <= span and (dry < _LIMIT or skipped >= 3))
                 or (gap <= span * _LIMIT and (dry < 32 or skipped >= 7)))

        sample = None
        if trace:
            probe = new_trace(x)
            answer = solve(probe)
            lo, hi = probe.lo, probe.hi
            span = hi - lo
            skipped = 0
            if lo <= previous <= hi:
                # The proof could have answered the preceding miss as well.
                dry = 0
            elif span:
                sample = x
        else:
            answer = solve(x)
            lo = hi = x
            skipped += 1

        if dry < _LIMIT:
            dry += 1
        previous, last_gap = x, gap

        if len(queue) == _LIMIT:
            # Second chance. A hit costs one flag write, no queue surgery.
            while queue[0].recent:
                queue[0].recent = False
                queue.rotate(-1)
            victim = queue.popleft()
            if victim.lo == victim.hi:
                del points[victim.lo]
            else:
                i = bisect_left(starts, victim.lo)
                starts.pop(i)
                bands.pop(i)

        hot = _Entry(lo, hi, answer, sample)
        queue.append(hot)
        if lo == hi:
            points[x] = hot
        else:
            # Complete trace intervals cannot partially overlap each other.
            # Older direct points inside this band can expire normally.
            i = bisect_left(starts, lo)
            starts.insert(i, lo)
            bands.insert(i, hot)
        return answer

    return query
