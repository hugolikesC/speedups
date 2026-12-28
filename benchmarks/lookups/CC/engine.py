"""Leftmost range minima using a sparse table of block winners."""

_SHIFT = 5
_SIZE = 1 << _SHIFT
_MASK = _SIZE - 1
_EMPTY = (None, None)


def _scan(values, left, right):
    value = min(values[left:right])
    return value, values.index(value, left, right)


def _repair(values, levels, left, right, first, stop):
    # Drop both boundary blocks. With no middle, at most two blocks remain.
    first += 1
    stop -= 1
    if first == stop:
        return _scan(values, left, right)

    row, width = levels[(stop - first).bit_length()]
    return min(
        _scan(values, left, first << _SHIFT),
        row[first],
        row[stop - width],
        _scan(values, stop << _SHIFT, right),
    )


class _SparseTable:
    __slots__ = ("_values", "_levels")

    def __init__(self, spec):
        self._values = spec
        row = [_scan(spec, i, i + _SIZE) for i in range(0, len(spec), _SIZE)]
        count = len(row)
        width = 1
        # Index by the bit length of the number of blocks in a query.
        levels = [None, (row, width)]
        while width * 2 <= count:
            # Each cell reuses one immutable answer from the preceding row.
            row = [a if a[0] <= b[0] else b for a, b in zip(row, row[width:])]
            width *= 2
            levels.append((row, width))
        self._levels = levels

    def apply(self, request):
        values, levels = self._values, self._levels
        answers = []
        for left, right in request:
            length = right - left
            if length <= _SIZE:
                if length == 0:
                    answers.append(_EMPTY)
                elif length == 1:
                    answers.append((values[left], left))
                else:
                    answers.append(_scan(values, left, right))
                continue

            # Round outwards. The two windows cover all intersected blocks.
            first = left >> _SHIFT
            stop = (right + _MASK) >> _SHIFT
            row, width = levels[(stop - first).bit_length()]
            a, b = row[first], row[stop - width]
            best = a if a[0] <= b[0] else b
            if left <= best[1] < right:
                answers.append(best)
            elif values[left] == best[0]:
                answers.append((best[0], left))
            else:
                answers.append(_repair(values, levels, left, right, first, stop))
        return tuple(answers)


def make(spec):
    return _SparseTable(spec)
