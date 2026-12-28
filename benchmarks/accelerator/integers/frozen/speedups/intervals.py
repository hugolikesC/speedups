"""Exact utilization reports over static, possibly overlapping time intervals."""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from operator import index
from typing import Iterable, NamedTuple, SupportsIndex


class Utilization(NamedTuple):
    """Statistics for one half-open time window, all measured in integer units."""

    overlaps: int  # number of input intervals intersecting the window
    total: int  # sum of clipped lengths, including concurrent activity
    covered: int  # length of the union in the window
    peak: int  # largest number simultaneously active


_EMPTY = Utilization(0, 0, 0, 0)
_SHIFT = 5
_BLOCK = 1 << _SHIFT


class _Peaks:
    """Range maximum with two boundary fragments and a table over whole blocks."""

    __slots__ = ("levels", "data")

    def __init__(self, data: list[int]):
        self.data = data
        row = [max(data[i:i + _BLOCK]) for i in range(0, len(data), _BLOCK)]
        self.levels = [row]
        step = 1
        while len(row) > step:
            row = list(map(max, row, row[step:]))
            self.levels.append(row)
            step <<= 1

    def maximum(self, first: int, last: int) -> int:
        """Largest depth at indices in [first, last], with first <= last."""
        p, q = first >> _SHIFT, last >> _SHIFT
        if q <= p + 1:
            return max(self.data[first:last + 1])
        # Two overlapping groups cover all complete interior blocks. A boundary
        # fragment can only improve the result if its full block can do so.
        level = (q - p - 1).bit_length() - 1
        row = self.levels[level]
        best = max(row[p + 1], row[q - (1 << level)])
        blocks = self.levels[0]
        if blocks[p] > best:
            best = max(best, max(self.data[first:(p + 1) << _SHIFT]))
        if blocks[q] > best:
            best = max(best, max(self.data[q << _SHIFT:last + 1]))
        return best


class IntervalIndex:
    """Build a read-only utilization index for arbitrary integer time windows.

    Intervals and queries are half-open. Repeated inputs count separately.
    Empty intervals have no effect. Endpoints may be negative or very large.
    All methods reject a reversed interval. No discretization is required.
    """

    __slots__ = ("_n", "_times", "_arrivals", "_depth", "_total", "_covered", "_peaks")

    _peak_type = _Peaks

    def __init__(self, intervals: Iterable[tuple[SupportsIndex, SupportsIndex]]):
        # Build start and end counts separately. At equal times even a zero net
        # change matters when counting how many distinct intervals intersect.
        starts: dict[int, int] = {}
        ends: dict[int, int] = {}
        for start, stop in intervals:
            a, b = index(start), index(stop)
            if a > b:
                raise ValueError("an interval cannot end before it starts")
            if a < b:
                starts[a] = starts.get(a, 0) + 1
                ends[b] = ends.get(b, 0) + 1
        self._times = sorted(starts.keys() | ends.keys())
        self._arrivals: list[int] = []
        self._depth: list[int] = []
        self._total: list[int] = []
        self._covered: list[int] = []
        arrivals = active = total = covered = prior = 0
        for t in self._times:
            if active:
                length = t - prior
                total += active * length
                covered += length
            inc = starts.get(t, 0)
            arrivals += inc
            active += inc - ends.get(t, 0)
            self._arrivals.append(arrivals)
            self._depth.append(active)
            self._total.append(total)
            self._covered.append(covered)
            prior = t
        self._n = arrivals
        self._peaks = self._peak_type(self._depth)

    def __len__(self) -> int:
        """Number of nonempty input intervals, including repeats."""
        return self._n

    def active(self, t: SupportsIndex) -> int:
        """Count intervals containing the instant t, including starts and excluding ends."""
        i = bisect_right(self._times, index(t)) - 1
        return 0 if i < 0 else self._depth[i]

    def query(self, start: SupportsIndex, stop: SupportsIndex) -> Utilization:
        """Compute overlap count, total duration, covered time and peak concurrency."""
        a, b = index(start), index(stop)
        if a > b:
            raise ValueError("a window cannot end before it starts")
        times = self._times
        if not times or a == b or b <= times[0] or a >= times[-1]:
            return _EMPTY
        i = bisect_right(times, a) - 1
        if i < 0:
            a, i = times[0], 0
        depth = self._depth
        first = depth[i]
        # The earlier bounds check guarantees i is before the final endpoint.
        if b <= times[i + 1]:
            return Utilization(first, first * (b - a), b - a, first) if first else _EMPTY
        j = bisect_left(times, b, i + 2) - 1
        last = depth[j]
        # The left state includes arrivals and departures at a. The right state
        # excludes all events at b. Integrate partial segments at both ends.
        left, right = a - times[i], b - times[j]
        return Utilization(
            self._arrivals[j] - self._arrivals[i] + first,
            self._total[j] - self._total[i] + last * right - first * left,
            self._covered[j] - self._covered[i] + (right if last else 0) - (left if first else 0),
            self._peaks.maximum(i, j),
        )
