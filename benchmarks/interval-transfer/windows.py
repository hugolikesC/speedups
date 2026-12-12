"""Online setup decisions for exact overlap reports on a static snapshot."""
from bisect import bisect_left, bisect_right
from functools import partial
from operator import index

from speedups.intervals import IntervalIndex, Utilization
from speedups.queries import AdaptiveQuery


_EMPTY = Utilization(0, 0, 0, 0)


class Columns:
    """Store only the two sorted endpoint columns. No interval identities."""

    def __init__(self, intervals):
        starts, ends = [], []
        for start, stop in intervals:
            a, b = index(start), index(stop)
            if a > b:
                raise ValueError("an interval cannot end before it starts")
            if a < b:
                starts.append(a)
                ends.append(b)
        starts.sort()
        ends.sort()
        self.starts, self.ends = starts, ends

    def locate(self, a, b):
        """Return a trivial answer or the active rank range and inner cuts."""
        if a > b:
            raise ValueError("a window cannot end before it starts")
        s, e = self.starts, self.ends
        if not s or a == b or b <= s[0] or a >= e[-1]:
            return _EMPTY
        lo = bisect_right(e, a)
        hi = bisect_left(s, b, lo)
        count = hi - lo
        if not count:
            return _EMPTY
        if s[hi - 1] <= a and e[lo] >= b:
            return Utilization(count, count * (b - a), b - a, count)
        left, right = max(a, s[lo]), min(b, e[hi - 1])
        if count == 1:
            return Utilization(1, right - left, right - left, 1)
        first = bisect_right(s, left, lo, hi)
        last = bisect_left(e, right, lo, hi)
        return left, right, lo, hi, first, last

    def scan(self, request):
        left, right, lo, hi, first, last = request
        s, e = self.starts, self.ends
        total = ((hi - last) * right + sum(e[lo:last])
                 - (first - lo) * left - sum(s[first:hi]))
        covered = right - left
        if first == hi or last == lo or s[hi - 1] < e[lo]:
            return Utilization(hi - lo, total, covered, hi - lo)
        # Scan the smaller set of interior events. Reverse time to use ends.
        if hi - first <= last - lo:
            peak = first - lo
            for i in range(first, hi):
                start = s[i]
                if start < e[i - peak]:
                    peak += 1
                if start > e[i - 1]:
                    covered -= start - e[i - 1]
        else:
            peak = hi - last
            for i in range(last - 1, lo - 1, -1):
                end = e[i]
                if end > s[i + peak]:
                    peak += 1
                if end < s[i + 1]:
                    covered -= s[i + 1] - end
        return Utilization(hi - lo, total, covered, peak)

    def quote(self, q, summary=False):
        _, _, lo, hi, first, last = q
        u, v = hi - first, last - lo
        if not u or not v or self.starts[hi - 1] < self.ends[lo]:
            return u + v, 128 if summary else 160
        direct = u + v + 7 * min(u, v)
        if summary:
            blocks = max(0, hi // 32 - (first + 31) // 32)
            return direct, 160 + 12 * (u - 32 * blocks) + 2 * blocks
        return direct, 96

    def query(self, start, stop):
        q = self.locate(index(start), index(stop))
        return q if isinstance(q, Utilization) else self.scan(q)


class RankBlocks:
    """One summary per 32 ordered pairs, with exact scans at the boundaries."""

    def __init__(self, columns):
        self.columns = columns
        s, e = columns.starts, columns.ends
        self.start_sum, self.end_sum = [0], [0]
        self.gaps, self.peaks = [0], []
        gap = 0
        for lo in range(0, len(s) - 31, 32):
            hi = lo + 32
            self.start_sum.append(self.start_sum[-1] + sum(s[lo:hi]))
            self.end_sum.append(self.end_sum[-1] + sum(e[lo:hi]))
            peak = lo + 1 - bisect_right(e, s[lo], 0, lo)
            if lo and s[lo] > e[lo - 1]:
                gap += s[lo] - e[lo - 1]
            for i in range(lo + 1, hi):
                t = s[i]
                if t < e[i - peak]:
                    peak += 1
                if t > e[i - 1]:
                    gap += t - e[i - 1]
            self.gaps.append(gap)
            self.peaks.append(peak)

    @staticmethod
    def _sum(values, prefix, lo, hi):
        a, b = (lo + 31) // 32, hi // 32
        if a >= b:
            return sum(values[lo:hi])
        return prefix[b] - prefix[a] + sum(values[lo:32*a]) + sum(values[32*b:hi])

    def scan(self, request):
        left, right, lo, hi, first, last = request
        if hi - first <= 32 and last - lo <= 32:
            return self.columns.scan(request)
        s, e = self.columns.starts, self.columns.ends
        total = ((hi - last) * right + self._sum(e, self.end_sum, lo, last)
                 - (first - lo) * left - self._sum(s, self.start_sum, first, hi))
        covered = right - left
        if first == hi or last == lo or s[hi - 1] < e[lo]:
            return Utilization(hi - lo, total, covered, hi - lo)
        peak = first - lo
        a, b = (first + 31) // 32, hi // 32
        if a < b:
            peak = max(peak, max(self.peaks[a:b]))
            covered -= self.gaps[b] - self.gaps[a]
            fragments = ((first, a * 32), (b * 32, hi))
        else:
            fragments = ((first, hi),)
        for start, stop in fragments:
            for i in range(start, stop):
                t = s[i]
                if i >= lo + peak and t < e[i - peak]:
                    peak += 1
                if t > e[i - 1]:
                    covered -= t - e[i - 1]
        return Utilization(hi - lo, total, covered, peak)

    def query(self, start, stop):
        q = self.columns.locate(index(start), index(stop))
        return q if isinstance(q, Utilization) else self.scan(q)


class WindowPlan:
    """Build hot regions on demand. Use block=0 for one global IntervalIndex gate.

    With positive block size, compact=True offers rank summaries on broad ranges.
    Set commit=False to route every nontrivial request through AdaptiveQuery.
    One sequential caller, one immutable snapshot, integer half-open windows.
    """

    def __init__(self, intervals, *, block=256, commit=True, compact=True):
        if type(block) is not int or block < 0:
            raise ValueError("block must be a nonnegative integer")
        self.columns = Columns(intervals)
        self.block = block
        self.gates = {}
        self.hot = [None] if commit else None
        self.wide = None
        if block and compact:
            c = self.columns
            self.wide = AdaptiveQuery(
                c.scan, partial(RankBlocks, c), RankBlocks.scan,
                build_cost=14 * len(c.starts) + 128, quote=partial(c.quote, summary=True),
            )

    def _make_gate(self, first, last):
        s, e = self.columns.starts, self.columns.ends
        hot = self.hot

        def build():
            # Equal-rank pairing preserves both endpoint multisets.
            return IntervalIndex(zip(s[first:last], e[first:last]))

        def serve(state, q):
            answer = state.query(q[0], q[1])
            if hot is not None:
                hot[0] = (first, last, state)
            return answer

        return AdaptiveQuery(self.columns.scan, build, serve,
                             build_cost=128 * (last - first) + 512, quote=self.columns.quote)

    def query(self, start, stop):
        a, b = index(start), index(stop)
        s, e = self.columns.starts, self.columns.ends
        if self.hot is not None and self.hot[0] is not None:
            first, last, state = self.hot[0]
            # A lower rank ends too early. A higher one starts too late.
            if (not first or e[first - 1] <= a) and (last == len(s) or s[last] >= b):
                return state.query(a, b)
        q = self.columns.locate(a, b)
        if isinstance(q, Utilization):
            return q
        lo, hi = q[2:4]
        if self.hot is not None and hi - lo <= 11:
            # At most ten interior starts and ten interior stops cost <= 90.
            return self.columns.scan(q)
        if self.block and hi - lo <= self.block:
            first = lo - lo % self.block
            last = min(len(s), first + 2 * self.block)
        elif self.wide is not None:
            return self.wide.query(q)
        else:
            first, last = 0, len(s)
        return self._index(first, last, q)

    def _index(self, first, last, q):
        key = first, last
        gate = self.gates.get(key)
        if gate is None:
            self.gates[key] = gate = self._make_gate(first, last)
        return gate.query(q)

    def built_rows(self):
        """Number of pairs passed to built indexes, counting shared ranks again."""
        count = sum(j - i for (i, j), gate in self.gates.items()
                    if gate.costs.built_at is not None)
        if self.wide is not None and self.wide.costs.built_at is not None:
            count += len(self.columns.starts)
        return count
