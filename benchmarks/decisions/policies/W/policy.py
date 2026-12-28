"""Cache comparison traces and count distinct missed reuse during direct calls."""

from bisect import bisect_left, bisect_right
from collections import OrderedDict


class _Setting:
    __slots__ = ("x", "lo", "hi")

    def __init__(self, x):
        self.x = x
        self.lo = 0
        self.hi = (1 << 63) - 1

    def __lt__(self, v):
        if self.x < v:
            if v <= self.hi:
                self.hi = v - 1
            return True
        if v > self.lo:
            self.lo = v
        return False

    def __le__(self, v):
        if self.x <= v:
            if v < self.hi:
                self.hi = v
            return True
        if v >= self.lo:
            self.lo = v + 1
        return False

    def __gt__(self, v):
        if self.x > v:
            if v >= self.lo:
                self.lo = v + 1
            return True
        if v < self.hi:
            self.hi = v
        return False

    def __ge__(self, v):
        if self.x >= v:
            if v > self.lo:
                self.lo = v
            return True
        if v <= self.hi:
            self.hi = v - 1
        return False

    def __eq__(self, v):
        if self.x == v:
            self.lo = self.hi = v
            return True
        # The trace excludes v. Keep its entire component containing x.
        if self.lo <= v <= self.hi:
            if self.x < v:
                self.hi = v - 1
            else:
                self.lo = v + 1
        return False

    def __ne__(self, v):
        return not self.__eq__(v)


class _Entry:
    __slots__ = ("lo", "hi", "answer", "witness")

    def __init__(self, lo, hi, answer, witness):
        self.lo = lo
        self.hi = hi
        self.answer = answer
        self.witness = witness


def make(solve):
    """Return an online evaluator for one immutable comparison problem."""
    starts = []
    live = OrderedDict()
    hot = None
    trials = 12
    skip = 0
    gap = 3

    def evaluate(x):
        nonlocal hot, trials, skip, gap
        entry = hot
        if entry is None or not entry.lo <= x <= entry.hi:
            pos = bisect_right(starts, x)
            entry = live[starts[pos - 1]] if pos else None
            if entry is not None and x <= entry.hi:
                live.move_to_end(entry.lo)
                hot = entry
            else:
                # A direct miss buys exact reuse and leaves a singleton
                # that can later witness a missed interval opportunity.
                witness = None
                if skip:
                    skip -= 1
                    answer = solve(x)
                    lo = hi = x
                    starts.insert(pos, x)
                else:
                    setting = _Setting(x)
                    answer = solve(setting)
                    lo, hi = setting.lo, setting.hi
                    if trials:
                        trials -= 1
                    if lo == hi:
                        starts.insert(pos, x)
                    else:
                        # Distinct trace components cannot overlap. Every
                        # start in this slice is a direct miss, even if
                        # it predates the current group of direct calls.
                        left = bisect_left(starts, lo, 0, pos)
                        right = bisect_right(starts, hi, pos)
                        forgone = right - left
                        if forgone:
                            for key in starts[left:right]:
                                del live[key]
                            trials = max(trials, min(24, 8 * forgone))
                            gap = 3
                        else:
                            witness = x
                        starts[left:right] = (lo,)
                    if not trials:
                        skip = gap
                        # After the ramp, alternate strides of 16 and 15
                        # misses to avoid sampling one fixed phase.
                        gap = 14 if gap == 15 else min(15, gap * 2 + 1)

                hot = live[lo] = _Entry(lo, hi, answer, witness)
                if len(live) > 128:
                    oldest, _ = live.popitem(last=False)
                    starts.pop(bisect_left(starts, oldest))
                return answer

        # An exact repeat gives no evidence in favor of tracing. Count
        # the first different setting per previously unconfirmed interval.
        if entry.witness is not None and entry.witness != x:
            entry.witness = None
            trials = max(8, trials)
            skip = 0
            gap = 3
        return entry.answer

    return evaluate
