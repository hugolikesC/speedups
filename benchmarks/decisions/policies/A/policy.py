"""Cache the integer interval witnessed by an ordinary comparison procedure."""

from bisect import bisect_left, bisect_right, insort


class _Probe:
    """Intersect inclusive bounds without arithmetic on out-of-domain limits."""
    __slots__ = ("x", "lo", "hi")

    def __lt__(self, b):
        if self.x < b:
            if b <= self.hi:
                self.hi = b - 1
            return True
        if b > self.lo:
            self.lo = b
        return False

    def __ge__(self, b):
        if self.x >= b:
            if b > self.lo:
                self.lo = b
            return True
        if b <= self.hi:
            self.hi = b - 1
        return False

    def __le__(self, b):
        if self.x <= b:
            if b < self.hi:
                self.hi = b
            return True
        if b >= self.lo:
            self.lo = b + 1
        return False

    def __gt__(self, b):
        if self.x > b:
            if b >= self.lo:
                self.lo = b + 1
            return True
        if b < self.hi:
            self.hi = b
        return False

    def __eq__(self, b):
        if self.x == b:
            self.lo = self.hi = b
            return True
        # Keep only the connected component containing this observation.
        if self.x < b:
            if b <= self.hi:
                self.hi = b - 1
        elif b >= self.lo:
            self.lo = b + 1
        return False

    def __ne__(self, b):
        return not self.__eq__(b)


def make(solve):
    """Return an online evaluator for one fixed, pure comparison problem."""
    probe = _Probe()
    records = {}  # All lower endpoints, including singleton decisions.
    starts = []   # Sorted lower endpoints of non-singleton intervals only.
    lo, hi, answer = 0, -1, None
    phase = left = 0
    collecting = True  # Fill spare slots with exact replies on singleton streams.
    pauses = (0, 0, 0, 1, 3, 7, 15, 31, 63)

    def query(x):
        nonlocal lo, hi, answer, phase, left, collecting
        if lo <= x <= hi:
            phase = 0  # Ignore any remaining pause after a hit.
            return answer
        paused = phase and left
        if paused and not collecting:
            # No index access here. An immediate repeat can still use this reply.
            left -= 1
            answer = solve(x)
            lo = hi = x
            return answer

        entry = records.get(x)
        if entry is None and starts:
            pos = bisect_right(starts, x)
            if pos:
                other = records[starts[pos - 1]]
                if x <= other[1]:
                    entry = other
        if entry is not None:
            lo, hi, answer = entry
            phase = 0
            return answer

        if paused:
            left -= 1
            answer = solve(x)
            lo = hi = x
        else:
            probe.x, probe.lo, probe.hi = x, 0, (1 << 63) - 1
            answer = solve(probe)
            lo, hi = probe.lo, probe.hi
            if phase < 8:
                phase += 1
            left = pauses[phase]

        # Leave one of the 128 reply slots for an unindexed direct answer.
        if len(records) == 127:
            first = next(iter(records))
            if records.pop(first)[1] != first:
                starts.pop(bisect_left(starts, first))
        records[lo] = lo, hi, answer
        if lo != hi:
            insort(starts, lo)
            collecting = False
        elif len(records) == 127:
            collecting = False
        return answer

    return query
