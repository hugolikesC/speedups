"""Fixed online controls. The single-interval control keeps one completed result."""
from functools import lru_cache

MAXIMUM = (1 << 63) - 1


class Range:
    __slots__ = ("x", "lo", "hi")

    def __init__(self, x):
        self.x, self.lo, self.hi = x, 0, MAXIMUM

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
            self.lo = self.hi = k
            return True
        # Pick only the component containing the observed setting.
        if self.x < k:
            if k <= self.hi:
                self.hi = k - 1
        elif k >= self.lo:
            self.lo = k + 1
        return False

    def __ne__(self, k):
        return not self.__eq__(k)


def direct(solve):
    return solve


def exact(solve):
    return lru_cache(maxsize=128)(solve)


def last(solve):
    lo = hi = -1
    answer = None

    def get(x):
        nonlocal lo, hi, answer
        if lo <= x <= hi:
            return answer
        arg = Range(x)
        answer = solve(arg)
        lo, hi = arg.lo, arg.hi
        return answer

    return get


BASE = dict(Direct=direct, Exact=exact, Last=last)
