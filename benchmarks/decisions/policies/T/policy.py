"""Reuse complete comparison traces over disjoint integer intervals."""

from bisect import bisect_left, bisect_right
from collections import OrderedDict


_MAX = (1 << 63) - 1
_LIMIT = 128
_SPANS = 2 * _LIMIT
_PROTECTED = 3 * _LIMIT // 4


class _Probe:
    __slots__ = ("point", "lo", "hi", "holes")

    def __init__(self, point):
        self.point = point
        self.lo = 0
        self.hi = _MAX
        self.holes = None

    def __lt__(self, bound):
        if self.point < bound:
            if bound <= self.hi:
                self.hi = bound - 1
            return True
        if bound > self.lo:
            self.lo = bound
        return False

    def __le__(self, bound):
        if self.point <= bound:
            if bound < self.hi:
                self.hi = bound
            return True
        if bound >= self.lo:
            self.lo = bound + 1
        return False

    def __ge__(self, bound):
        return not self.__lt__(bound)

    def __gt__(self, bound):
        return not self.__le__(bound)

    def __eq__(self, bound):
        if self.point == bound:
            self.lo = self.hi = bound
            return True
        if self.lo <= bound <= self.hi:
            if bound == self.lo:
                self.lo += 1
            elif bound == self.hi:
                self.hi -= 1
            elif self.holes is None:
                self.holes = {bound}
            elif len(self.holes) < _LIMIT:
                self.holes.add(bound)
            elif bound not in self.holes:
                # Further exclusions partition the domain by side.
                if bound < self.point:
                    self.lo = bound + 1
                else:
                    self.hi = bound - 1
        return False

    def __ne__(self, bound):
        return not self.__eq__(bound)

    def parts(self):
        lo, hi = self.lo, self.hi
        if self.holes is None or lo == hi:
            return ((lo, hi),)
        result = []
        for cut in sorted(self.holes):
            if cut > hi:
                break
            if cut >= lo:
                if lo < cut:
                    result.append((lo, cut - 1))
                lo = cut + 1
        if lo <= hi:
            result.append((lo, hi))
        return result


class _Record:
    """One reply can own multiple spans. Queue keys use record identity."""
    __slots__ = ("answer", "starts", "protected")

    def __init__(self, answer, parts):
        self.answer = answer
        self.starts = tuple(lo for lo, hi in parts)
        self.protected = False


class _Index:
    __slots__ = ("solve", "starts", "spans", "recent", "protected", "last",
                 "singletons", "skip", "evaluations", "direct")

    def __init__(self, solve):
        self.solve = solve
        self.starts = []
        self.spans = []
        self.recent = OrderedDict()
        self.protected = OrderedDict()
        self.last = (1, 0, None)
        self.singletons = 0
        self.skip = 0
        self.evaluations = 0
        self.direct = 0

    def _touch(self, record):
        self.singletons = 0
        if record.protected:
            self.protected.move_to_end(record)
            return
        del self.recent[record]
        self.protected[record] = None
        record.protected = True
        if len(self.protected) > _PROTECTED:
            older, _ = self.protected.popitem(last=False)
            older.protected = False
            self.recent[older] = None

    def _miss(self, x):
        if self.evaluations < _MAX:
            self.evaluations += 1
        # Slow admission after a cache's worth of singleton misses. Leave
        # incumbents searchable even during a burst of uncached calls.
        if self.skip:
            self.skip -= 1
            if self.direct < _MAX:
                self.direct += 1
            return self.solve(x)
        probe = _Probe(x)
        answer = self.solve(probe)
        if probe.lo == probe.hi:
            if self.singletons < _LIMIT:
                self.singletons += 1
            if self.singletons == _LIMIT:
                self.skip = 7
        else:
            self.singletons = 0
        parts = probe.parts()
        starts, spans = self.starts, self.spans
        while (len(self.recent) + len(self.protected) >= _LIMIT
               or len(starts) + len(parts) > _SPANS):
            victim, _ = (self.recent or self.protected).popitem(last=False)
            for start in victim.starts:
                pos = bisect_left(starts, start)
                starts.pop(pos)
                spans.pop(pos)

        record = _Record(answer, parts)
        self.recent[record] = None
        for lo, hi in parts:
            pos = bisect_left(starts, lo)
            span = (lo, hi, record)
            starts.insert(pos, lo)
            spans.insert(pos, span)
            if lo <= x <= hi:
                self.last = span
        return answer

    def __call__(self, x):
        lo, hi, record = self.last
        if lo <= x <= hi:
            if not record.protected:
                self._touch(record)
            return record.answer
        pos = bisect_right(self.starts, x) - 1
        if pos >= 0:
            span = self.spans[pos]
            if x <= span[1]:
                self.last = span
                self._touch(span[2])
                return span[2].answer
        return self._miss(x)


def make(solve):
    """Return a fresh online evaluator for one fixed comparison-only solver."""
    return _Index(solve)
