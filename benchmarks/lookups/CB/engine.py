"""First minima of half-open ranges on an immutable tuple of integers."""

_BLOCK = 16


def _scan(values, left, right):
    value = min(values[left:right])
    return value, values.index(value, left, right)


class _Index:
    __slots__ = ("_values", "_rows")

    def __init__(self, values):
        self._values = values
        n = len(values)
        row = tuple(_scan(values, i, min(i + _BLOCK, n))
                    for i in range(0, n, _BLOCK))
        rows = [row]
        span = 1
        while 2 * span <= len(rows[0]):
            # Combine adjacent spans. Each entry keeps the original index.
            row = tuple(map(min, row, row[span:]))
            rows.append(row)
            span *= 2
        self._rows = tuple(rows)

    def _query(self, interval):
        left, right = interval
        length = right - left
        if length <= _BLOCK:
            if length == 0:
                return None, None
            if length == 1:
                return self._values[left], left
            return _scan(self._values, left, right)

        # Two overlapping spans cover every block touched by the query.
        first = left // _BLOCK
        stop = (right - 1) // _BLOCK + 1
        k = (stop - first).bit_length() - 1
        row = self._rows[k]
        a, b = row[first], row[stop - (1 << k)]
        best = a if a <= b else b
        if left <= best[1] < right:
            return best

        # Split off the edge containing the excluded winner. Its in-range
        # part fits one scan. At most the other edge can need another split.
        cut = (first + 1) * _BLOCK if best[1] < left else (stop - 1) * _BLOCK
        return min(self._query((left, cut)), self._query((cut, right)))

    def apply(self, request):
        return tuple(map(self._query, request))


def make(spec):
    return _Index(spec)
