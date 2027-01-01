"""Reuse comparison traces with a bounded second-chance interval cache."""

from bisect import bisect_left, bisect_right
from collections import deque


_MAX = (1 << 63) - 1
_PAUSES = (0, 0, 0, 4, 8, 16, 31, 32)


class _Probe:
    """Keep inclusive bounds on the component containing the current input."""

    __slots__ = ("x", "lo", "hi")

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
        if self.x > k:
            if k >= self.lo:
                self.lo = k + 1
            return True
        if k < self.hi:
            self.hi = k
        return False

    def __ge__(self, k):
        if self.x >= k:
            if k > self.lo:
                self.lo = k
            return True
        if k <= self.hi:
            self.hi = k - 1
        return False

    def __eq__(self, k):
        if self.x == k:
            self.lo = self.hi = k
            return True
        if self.x < k:
            if k <= self.hi:
                self.hi = k - 1
        elif k >= self.lo:
            self.lo = k + 1
        return False

    def __ne__(self, k):
        return not self.__eq__(k)


def make(solve):
    """Return an independent online evaluator for a fixed pure solver."""
    probe = _Probe()
    starts, entries, ring = [], [], deque()
    # Two front references, both pointing into the same index once populated.
    current = [1, 0, None, False]
    protected = None
    lo, hi = 1, 0
    misses = pause = 0
    raw_key, raw_answer = -1, None

    def evaluate(x):
        nonlocal current, protected, lo, hi, misses, pause, raw_key, raw_answer
        if lo <= x <= hi:
            if not current[3]:
                current[3] = True
                misses = pause = 0
            return current[2]
        if protected is not None and protected[0] <= x <= protected[1]:
            if misses:
                protected[3] = True
                misses = pause = 0
            return protected[2]

        # During a miss streak only the two intervals above and the last
        # direct input get a lookup. A hit restores full admission.
        if pause:
            if x == raw_key:
                misses = pause = 0
                return raw_answer
            pause -= 1
            raw_answer = solve(x)
            raw_key = x
            return raw_answer

        if current[3]:
            protected = current
        i = bisect_right(starts, x)
        if i and x <= entries[i - 1][1]:
            current = entries[i - 1]
            lo, hi = current[0], current[1]
            current[3] = True
            misses = 0
            return current[2]

        probe.x, probe.lo, probe.hi = x, 0, _MAX
        answer = solve(probe)
        if len(ring) == 127:
            # Give a reused entry one extra turn, and pin the protected one.
            while ring[0] is protected or ring[0][3]:
                ring[0][3] = False
                ring.rotate(-1)
            victim = ring.popleft()
            j = bisect_left(starts, victim[0])
            del starts[j], entries[j]
            if j < i:
                i -= 1

        lo, hi = probe.lo, probe.hi
        current = [lo, hi, answer, False]
        starts.insert(i, lo)
        entries.insert(i, current)
        ring.append(current)
        pause = _PAUSES[misses]
        misses = misses + 1 if misses < 7 else 6
        return answer

    return evaluate
