"""Optional sparse-range candidates for an unsorted exact integer column.

The caller supplies a prevalidated snapshot, integer bounds or None, and valid
row positions. A declined posting means the ordinary filter must still check
the range. Limits affect planning only. No matches are truncated here.
"""

from bisect import bisect_left


class ValueIndex:
    """Sort a column once and retain its values and original row positions."""

    __slots__ = ('_values', '_ids')

    def __init__(self, rows, field):
        values = tuple(row[field] for row in rows)
        # Stable order keeps the posting of each individual value sorted.
        self._ids = tuple(sorted(range(len(values)), key=values.__getitem__))
        self._values = tuple(map(values.__getitem__, self._ids))

    def bounds(self, lower=None, upper=None):
        """Return half-open value ranks covering lower <= value < upper.

        Either bound can be open. Equality to v uses bounds(v, v+1), which
        remains exact for arbitrary Python integers. Reversed ranges are empty.
        """
        values = self._values
        left = 0 if lower is None else bisect_left(values, lower)
        right = len(values) if upper is None else bisect_left(values, upper, left)
        return left, right

    def posting(self, bounds, start=0, stop=None, *, competing=None, limit=None):
        """Return exact ascending IDs in [start, stop), or None for a scan.

        bounds must come from this index. competing can supply a smaller count
        of rows available from a competing equality posting in this interval.
        Both competing and limit are optional nonnegative integers.
        """
        left, right = bounds
        ids = self._ids
        n = len(ids)
        if stop is None:
            stop = n
        if left >= right or start >= stop:
            return ()

        single = self._values[left] == self._values[right-1]
        if single:
            # One tied value permits a second pair of bisections by row ID.
            left = bisect_left(ids, start, left, right)
            right = bisect_left(ids, stop, left, right)
            if left == right:
                return ()

        # Sorting k positions costs more than testing k rows. Stay conservative
        # when the row interval, an equality source or a small limit is cheaper.
        k = right - left
        budget = stop - start if competing is None else min(stop-start, competing)
        if 8*k > budget:
            return None
        if limit is not None and 8*k*k > limit*n:
            return None

        if single:
            return ids[left:right]
        if start == 0 and stop == n:
            return tuple(sorted(ids[left:right]))
        return tuple(sorted(i for i in ids[left:right] if start <= i < stop))
