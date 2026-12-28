"""Two baselines for leftmost range minima on an immutable integer tuple."""

_WIDTH = 64
_EMPTY = (None, None)


def _direct(data, left, right):
    if left == right:
        return _EMPTY
    value = min(data[left:right])
    return value, data.index(value, left, right)


class Whole:
    """Scan each requested interval directly."""

    __slots__ = ("_data",)

    def __init__(self, spec):
        self._data = spec

    def apply(self, request):
        data = self._data
        return tuple(_direct(data, left, right) for left, right in request)


class Basic:
    """Store the minimum and its first absolute index per complete block."""

    __slots__ = ("_data", "_blocks")

    def __init__(self, spec):
        self._data = spec
        self._blocks = tuple(
            _direct(spec, end - _WIDTH, end)
            for end in range(_WIDTH, len(spec) + 1, _WIDTH)
        )

    def apply(self, request):
        data, blocks = self._data, self._blocks
        answers = []
        for left, right in request:
            first = (left + _WIDTH - 1) // _WIDTH
            stop = right // _WIDTH
            if first >= stop:
                answers.append(_direct(data, left, right))
                continue

            # Pair ordering breaks ties by the earliest original index.
            best = blocks[first] if stop == first + 1 else min(blocks[first:stop])
            start, end = first * _WIDTH, stop * _WIDTH
            if left < start:
                value = min(data[left:start])
                if value <= best[0]:  # The prefix wins ties.
                    best = value, data.index(value, left, start)
            if end < right:
                value = min(data[end:right])
                if value < best[0]:  # The suffix loses ties.
                    best = value, data.index(value, end, right)
            answers.append(best)
        return tuple(answers)
