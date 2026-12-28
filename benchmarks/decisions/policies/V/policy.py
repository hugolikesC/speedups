"""Online move-to-front reuse for deterministic integer comparisons."""

from bisect import bisect_left, bisect_right
from collections import OrderedDict


class _Probe:
    """Preserve the observed booleans on [lo, stop) minus up to four points."""

    __slots__ = ("x", "lo", "stop", "holes")

    def __init__(self, x):
        self.x = x
        self.lo = 0
        self.stop = 1 << 63
        self.holes = ()

    def __lt__(self, k):
        if self.x < k:
            if k < self.stop:
                self.stop = k
            return True
        if k > self.lo:
            self.lo = k
        return False

    def __ge__(self, k):
        return not self.__lt__(k)

    def __gt__(self, k):
        if self.x > k:
            if k >= self.lo:
                self.lo = k + 1
            return True
        if k < self.stop:
            self.stop = k + 1
        return False

    def __le__(self, k):
        return not self.__gt__(k)

    def __eq__(self, k):
        if self.x == k:
            self.lo = self.x
            self.stop = self.x + 1
            self.holes = ()
            return True
        if self.lo <= k < self.stop and k not in self.holes:
            if len(self.holes) < 4:
                self.holes += (k,)
            elif self.x < k:
                self.stop = k
            else:
                self.lo = k + 1
        return False

    def __ne__(self, k):
        return not self.__eq__(k)


class _Policy:
    """One recency list. Range keys are lo, single-point keys are ~x."""

    __slots__ = ("solve", "book", "starts", "front", "rank", "skip")

    def __init__(self, solve):
        self.solve = solve
        self.book = OrderedDict()
        self.starts = []  # Sorted range keys only
        self.front = (0, 0, (), None)
        self.rank = -1    # Position in starts, or -1 for a single point
        self.skip = 0

    def _touch(self, key, row, pos):
        self.book.move_to_end(key, last=False)
        self.front = row
        self.rank = pos
        return row[3]

    def _admit(self, key, row, pos):
        book = self.book
        starts = self.starts
        if len(book) == 128:
            old, _ = book.popitem()
            if old >= 0:
                index = bisect_left(starts, old)
                starts.pop(index)
                if index < pos:
                    pos -= 1
        if pos >= 0:
            starts.insert(pos, key)
        book[key] = row
        return self._touch(key, row, pos)

    def _point(self, x, answer):
        return self._admit(~x, (x, x + 1, (), answer), -1)

    def __call__(self, x):
        lo, stop, holes, answer = self.front
        inside = lo <= x < stop
        if inside and x not in holes:
            return answer

        starts = self.starts
        book = self.book
        if len(book) > len(starts):
            key = ~x
            row = book.get(key)
            if row is not None:
                return self._touch(key, row, -1)
        if inside:  # Excluded equality point in the front range
            return self._point(x, self.solve(x))

        left = 0
        right = len(starts)
        rank = self.rank
        if rank >= 0:  # Never test the front again
            if x < lo:
                right = rank
            else:
                left = rank + 1
        pos = bisect_right(starts, x, left, right)
        if pos > left:
            key = starts[pos - 1]
            row = book[key]
            if x < row[1]:
                if x in row[2]:
                    return self._point(x, self.solve(x))
                return self._touch(key, row, pos - 1)

        # In a point-only cache, periodically sample for a return to reuse.
        if not starts and len(book) >= 32:
            if self.skip:
                self.skip -= 1
                return self._point(x, self.solve(x))
            self.skip = 15

        probe = _Probe(x)
        result = self.solve(probe)
        if probe.stop == probe.lo + 1:
            return self._point(x, result)
        self.skip = 0
        # Different non-point traces have disjoint hulls. The search for
        # x already found the insertion position for the new lower bound.
        row = (probe.lo, probe.stop, probe.holes, result)
        return self._admit(probe.lo, row, pos)


def make(solve):
    """Create an independent online callable for one fixed pure solver."""
    return _Policy(solve)
