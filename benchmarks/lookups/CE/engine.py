"""Online half-open range minima with a compact 16-way segment tree."""

_FANOUT = 16
_SCAN = 2 * _FANOUT
_ABOVE = (10**9 + 1, 0)


def _leaf_min(values, start, stop):
    value = min(values[start:stop])
    return value, values.index(value, start, stop)


class _Tree:
    __slots__ = ("_values", "_levels")

    def __init__(self, spec):
        self._values = spec
        levels = []
        b = _FANOUT
        # Only complete groups can be passed up by a query.
        if len(spec) > _SCAN:
            row = tuple(_leaf_min(spec, i, i + b)
                        for i in range(0, len(spec) - b + 1, b))
            levels.append(row)
            while len(row) > _SCAN:
                row = tuple(min(row[i:i + b])
                            for i in range(0, len(row) - b + 1, b))
                levels.append(row)
        self._levels = tuple(levels)

    def apply(self, request):
        values = self._values
        levels = self._levels
        b = _FANOUT
        answers = []
        for left, right in request:
            if left == right:
                answers.append((None, None))
                continue
            if right - left <= _SCAN:
                answers.append(_leaf_min(values, left, right))
                continue

            # [lo, hi) is the nonempty range of complete leaf blocks.
            lo, hi = (left + b - 1) // b, right // b
            start, stop = lo * b, hi * b
            best = _ABOVE
            for row in levels:
                if hi - lo <= _SCAN:
                    best = min(best, min(row[lo:hi]))
                    break
                # Reduce both ends and promote just the whole groups.
                first, end = (lo + b - 1) // b, hi // b
                best = min(row[lo:first * b] + (best,) + row[end * b:hi])
                lo, hi = first, end

            # An equal value wins on the left and loses on the right.
            if left < start:
                value = min(values[left:start])
                if value <= best[0]:
                    best = value, values.index(value, left, start)
            if stop < right:
                value = min(values[stop:right])
                if value < best[0]:
                    best = value, values.index(value, stop, right)
            answers.append(best)
        return tuple(answers)


def make(spec):
    """Build an independent engine over an immutable tuple of integers."""
    return _Tree(spec)
